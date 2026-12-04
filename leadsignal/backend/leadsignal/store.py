import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .models import BUSY_STAGES, Analysis, Draft, Lead, LeadInput, Stage, Status
from .public_source import Candidate, company_key, domain


class DuplicateLead(Exception):
    def __init__(self, lead: Lead):
        self.lead = lead
        super().__init__(f"Already exists: {lead.company_name} (lead #{lead.id}).")


class Store:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self, demo: bool):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY,
                company_name TEXT NOT NULL,
                industry TEXT, website TEXT, contact_name TEXT, contact_email TEXT,
                contact_phone TEXT, description TEXT, status TEXT NOT NULL,
                analysis TEXT, created_at TEXT NOT NULL DEFAULT
                    (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
            )""")
            columns = {row["name"] for row in db.execute("PRAGMA table_info(leads)")}
            additions = {
                "pipeline_stage": "TEXT NOT NULL DEFAULT 'idle'",
                "workflow_error": "TEXT",
                "attempts": "INTEGER NOT NULL DEFAULT 0",
                "stage_since": "REAL NOT NULL DEFAULT 0",
                "source_id": "TEXT",
                "sourced_fields": "TEXT NOT NULL DEFAULT '[]'",
                "draft": "TEXT",
            }
            for name, definition in additions.items():
                if name not in columns:
                    db.execute(f"ALTER TABLE leads ADD COLUMN {name} {definition}")
            db.execute("CREATE INDEX IF NOT EXISTS leads_stage ON leads(pipeline_stage, id)")
            db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY)")
            if demo and db.execute("INSERT OR IGNORE INTO settings VALUES ('demo_seeded')").rowcount:
                from .demo import demo_leads
                for lead, analysis in demo_leads():
                    self.insert(db, lead, analysis)

    @staticmethod
    def decode(row):
        if row is None:
            return None
        values = dict(row)
        values["analysis"] = json.loads(values["analysis"]) if values["analysis"] else None
        values.pop("stage_since", None)
        values["sourced_fields"] = json.loads(values["sourced_fields"])
        values["draft"] = json.loads(values["draft"]) if values["draft"] else None
        return Lead.model_validate(values)

    @staticmethod
    def insert(db, lead: LeadInput, analysis: Analysis | None = None):
        values = lead.model_dump(mode="json", include=set(LeadInput.model_fields))
        values["analysis"] = analysis.model_dump_json() if analysis else None
        columns = ", ".join(values)
        placeholders = ", ".join(f":{key}" for key in values)
        return db.execute(f"INSERT INTO leads ({columns}) VALUES ({placeholders})", values).lastrowid

    @staticmethod
    def duplicate(lead: LeadInput, existing: list[Lead], exclude_id: int = 0) -> Lead | None:
        website = domain(lead.website)
        name = company_key(lead.company_name)
        source = getattr(lead, "source_id", None)
        for other in existing:
            if other.id == exclude_id:
                continue
            other_website = domain(other.website)
            if (source and source == other.source_id
                or website and website == other_website
                or name and name == company_key(other.company_name) and not (website and other_website)):
                return other
        return None

    def add(self, leads: list[LeadInput], *, queue: bool = False, skip_duplicates: bool = False):
        added = []
        duplicates = []
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = [self.decode(row) for row in db.execute("SELECT * FROM leads ORDER BY id")]
            for lead in leads:
                duplicate = self.duplicate(lead, existing)
                if duplicate:
                    if not skip_duplicates:
                        raise DuplicateLead(duplicate)
                    duplicates.append(duplicate)
                    continue
                lead_id = self.insert(db, lead)
                if isinstance(lead, Candidate):
                    fields = [key for key in ("company_name", "website", "description") if getattr(lead, key)]
                    db.execute("UPDATE leads SET source_id = ?, sourced_fields = ? WHERE id = ?",
                               (lead.source_id, json.dumps(fields), lead_id))
                if queue:
                    db.execute("UPDATE leads SET pipeline_stage = ?, attempts = 1 WHERE id = ?", (Stage.QUEUED, lead_id))
                inserted = self.decode(db.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone())
                added.append(inserted)
                existing.append(inserted)
        return added, duplicates

    def queue(self, lead_id: int) -> Lead | None:
        marks = ",".join("?" for _ in BUSY_STAGES)
        with self.connect() as db:
            return self.decode(db.execute(
                f"""UPDATE leads SET pipeline_stage = ?, attempts = attempts + 1, workflow_error = NULL
                    WHERE id = ? AND pipeline_stage NOT IN ({marks}) RETURNING *""",
                (Stage.QUEUED, lead_id, *BUSY_STAGES),
            ).fetchone())

    def next_in_stage(self, stage: Stage) -> Lead | None:
        with self.connect() as db:
            return self.decode(db.execute("SELECT * FROM leads WHERE pipeline_stage = ? ORDER BY id LIMIT 1", (stage,)).fetchone())

    def transition(self, lead: Lead, stage: Stage, error: str | None = None) -> Lead | None:
        with self.connect() as db:
            return self.decode(db.execute(
                """UPDATE leads SET pipeline_stage = ?, workflow_error = ?, stage_since = unixepoch('now')
                   WHERE id = ? AND pipeline_stage = ? AND attempts = ? RETURNING *""",
                (stage, error, lead.id, lead.pipeline_stage, lead.attempts),
            ).fetchone())

    def expire_runs(self, *, startup: bool = False):
        with self.connect() as db:
            db.execute("""UPDATE leads SET pipeline_stage = ?, workflow_error = ?
                WHERE pipeline_stage = ? AND stage_since < unixepoch('now') - 90""",
                (Stage.FAILED, "Activepieces did not call back. Check the flow run, then retry.", Stage.AWAITING))
            if startup:
                db.execute("""UPDATE leads SET pipeline_stage = ?, workflow_error = ?
                    WHERE pipeline_stage IN (?, ?, ?)""",
                    (Stage.FAILED, "Processing was interrupted. Retry to restart.", Stage.ENRICHING, Stage.QUALIFYING, Stage.DRAFTING))

    def enrich(self, lead: Lead, values: dict, source_id: str | None) -> Lead:
        if source_id is None:
            return lead
        updated = Candidate.model_validate(
            lead.model_dump(include=set(LeadInput.model_fields)) | values | {"source_id": source_id},
        )
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = [self.decode(row) for row in db.execute("SELECT * FROM leads WHERE id != ?", (lead.id,))]
            duplicate = self.duplicate(updated, existing, lead.id)
            if duplicate:
                raise DuplicateLead(duplicate)
            fields = sorted(set(lead.sourced_fields) | values.keys())
            return self.decode(db.execute(
                """UPDATE leads SET industry = ?, website = ?, contact_email = ?, description = ?,
                   source_id = ?, sourced_fields = ? WHERE id = ? RETURNING *""",
                (updated.industry, updated.website, updated.contact_email, updated.description,
                 source_id, json.dumps(fields), lead.id),
            ).fetchone())

    def finish(self, lead: Lead, draft: Draft):
        with self.connect() as db:
            db.execute("""UPDATE leads SET pipeline_stage = ?, draft = ?
                          WHERE id = ? AND pipeline_stage = ? AND attempts = ?""",
                       (Stage.COMPLETE, draft.model_dump_json(), lead.id, Stage.DRAFTING, lead.attempts))

    def list(self):
        with self.connect() as db:
            return [self.decode(row) for row in db.execute("SELECT * FROM leads ORDER BY id DESC")]

    def get(self, lead_id: int):
        with self.connect() as db:
            return self.decode(db.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone())

    def update_status(self, lead_id: int, status: Status):
        with self.connect() as db:
            return self.decode(db.execute("UPDATE leads SET status = ? WHERE id = ? RETURNING *", (status.value, lead_id)).fetchone())

    def save_analysis(self, lead_id: int, analysis: Analysis):
        with self.connect() as db:
            return self.decode(db.execute("UPDATE leads SET analysis = ? WHERE id = ? RETURNING *", (analysis.model_dump_json(), lead_id)).fetchone())
