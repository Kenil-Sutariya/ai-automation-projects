from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional, Union

from .schemas import ApprovalStatus, Classification, EmailIngest, ProcessingStatus


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, path: Union[Path, str]):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                PRAGMA journal_mode = WAL;
                CREATE TABLE IF NOT EXISTS emails (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_message_id TEXT NOT NULL UNIQUE,
                    sender TEXT NOT NULL,
                    subject TEXT NOT NULL DEFAULT '',
                    body TEXT NOT NULL DEFAULT '',
                    received_at TEXT NOT NULL,
                    category TEXT,
                    priority TEXT,
                    sentiment TEXT,
                    language TEXT,
                    department TEXT,
                    summary TEXT,
                    suggested_action TEXT,
                    entities_json TEXT NOT NULL DEFAULT '[]',
                    draft_response TEXT,
                    processing_status TEXT NOT NULL,
                    approval_status TEXT NOT NULL,
                    model_name TEXT,
                    is_mock INTEGER NOT NULL DEFAULT 0,
                    processing_latency_ms REAL,
                    error_info TEXT,
                    sent_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_emails_status ON emails(processing_status);
                CREATE INDEX IF NOT EXISTS idx_emails_category ON emails(category);
                CREATE TABLE IF NOT EXISTS audit_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email_id INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    from_status TEXT,
                    to_status TEXT,
                    actor TEXT NOT NULL,
                    details TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(email_id) REFERENCES emails(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_audit_email ON audit_events(email_id, created_at);
                """
            )

    @staticmethod
    def _row(row: Optional[sqlite3.Row]) -> Optional[dict[str, Any]]:
        if row is None:
            return None
        item = dict(row)
        item["entities"] = json.loads(item.pop("entities_json") or "[]")
        item["is_mock"] = bool(item["is_mock"])
        return item

    def create_received(self, email: EmailIngest) -> tuple[dict[str, Any], bool]:
        now = utc_now()
        received = (email.received_at or datetime.now(timezone.utc)).isoformat()
        with self.connect() as conn:
            try:
                cursor = conn.execute(
                    """INSERT INTO emails (
                        source_message_id, sender, subject, body, received_at,
                        processing_status, approval_status, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        email.source_message_id,
                        email.sender,
                        email.subject,
                        email.body,
                        received,
                        ProcessingStatus.RECEIVED,
                        ApprovalStatus.PENDING,
                        now,
                        now,
                    ),
                )
                email_id = cursor.lastrowid
                conn.execute(
                    """INSERT INTO audit_events
                    (email_id, event_type, to_status, actor, details, created_at)
                    VALUES (?, 'ingested', ?, 'system', ?, ?)""",
                    (email_id, ProcessingStatus.RECEIVED, "Message accepted", now),
                )
                row = conn.execute(
                    "SELECT * FROM emails WHERE id = ?", (email_id,)
                ).fetchone()
                return self._row(row), True  # type: ignore[return-value]
            except sqlite3.IntegrityError:
                row = conn.execute(
                    "SELECT * FROM emails WHERE source_message_id = ?",
                    (email.source_message_id,),
                ).fetchone()
                return self._row(row), False  # type: ignore[return-value]

    def mark_processing(self, email_id: int) -> None:
        self._transition(
            email_id, ProcessingStatus.RECEIVED, ProcessingStatus.PROCESSING, "system"
        )

    def save_classification(
        self,
        email_id: int,
        classification: Classification,
        department: str,
        model_name: str,
        is_mock: bool,
        latency_ms: float,
    ) -> dict[str, Any]:
        now = utc_now()
        with self.connect() as conn:
            current = conn.execute(
                "SELECT processing_status FROM emails WHERE id = ?", (email_id,)
            ).fetchone()
            if (
                not current
                or current["processing_status"] != ProcessingStatus.PROCESSING
            ):
                raise ValueError("email is not processing")
            conn.execute(
                """UPDATE emails SET category=?, priority=?, sentiment=?, language=?, department=?,
                summary=?, suggested_action=?, entities_json=?, draft_response=?, processing_status=?,
                approval_status=?, model_name=?, is_mock=?, processing_latency_ms=?, error_info=NULL,
                updated_at=? WHERE id=?""",
                (
                    classification.category,
                    classification.priority,
                    classification.sentiment,
                    classification.language,
                    department,
                    classification.summary,
                    classification.suggested_action,
                    json.dumps(
                        [
                            entity.model_dump()
                            for entity in classification.relevant_entities
                        ]
                    ),
                    classification.draft_reply,
                    ProcessingStatus.PENDING_APPROVAL,
                    ApprovalStatus.NOT_APPLICABLE
                    if classification.category.value == "spam"
                    else ApprovalStatus.PENDING,
                    model_name,
                    int(is_mock),
                    latency_ms,
                    now,
                    email_id,
                ),
            )
            conn.execute(
                """INSERT INTO audit_events
                (email_id,event_type,from_status,to_status,actor,details,created_at)
                VALUES (?, 'classified', ?, ?, 'system', ?, ?)""",
                (
                    email_id,
                    ProcessingStatus.PROCESSING,
                    ProcessingStatus.PENDING_APPROVAL,
                    f"model={model_name}; mock={is_mock}",
                    now,
                ),
            )
            return self._row(
                conn.execute("SELECT * FROM emails WHERE id=?", (email_id,)).fetchone()
            )  # type: ignore[return-value]

    def mark_failed(
        self, email_id: int, error: str, latency_ms: Optional[float] = None
    ) -> dict[str, Any]:
        now = utc_now()
        with self.connect() as conn:
            conn.execute(
                """UPDATE emails SET processing_status=?, approval_status=?, error_info=?,
                processing_latency_ms=?, updated_at=? WHERE id=?""",
                (
                    ProcessingStatus.FAILED,
                    ApprovalStatus.PENDING,
                    error[:2000],
                    latency_ms,
                    now,
                    email_id,
                ),
            )
            conn.execute(
                """INSERT INTO audit_events
                (email_id,event_type,from_status,to_status,actor,details,created_at)
                VALUES (?, 'processing_failed', ?, ?, 'system', ?, ?)""",
                (
                    email_id,
                    ProcessingStatus.PROCESSING,
                    ProcessingStatus.FAILED,
                    error[:1000],
                    now,
                ),
            )
            return self._row(
                conn.execute("SELECT * FROM emails WHERE id=?", (email_id,)).fetchone()
            )  # type: ignore[return-value]

    def _transition(
        self,
        email_id: int,
        expected: ProcessingStatus,
        target: ProcessingStatus,
        actor: str,
        details: Optional[str] = None,
        approval_status: Optional[ApprovalStatus] = None,
        draft_response: Optional[str] = None,
        sent_at: Optional[str] = None,
    ) -> dict[str, Any]:
        now = utc_now()
        with self.connect() as conn:
            values: list[Any] = [target, now]
            assignments = "processing_status=?, updated_at=?"
            if approval_status is not None:
                assignments += ", approval_status=?"
                values.append(approval_status)
            if draft_response is not None:
                assignments += ", draft_response=?"
                values.append(draft_response)
            if sent_at is not None:
                assignments += ", sent_at=?"
                values.append(sent_at)
            values.extend([email_id, expected])
            cursor = conn.execute(
                f"UPDATE emails SET {assignments} WHERE id=? AND processing_status=?",
                values,
            )
            if cursor.rowcount != 1:
                existing = conn.execute(
                    "SELECT processing_status FROM emails WHERE id=?", (email_id,)
                ).fetchone()
                if not existing:
                    raise KeyError(email_id)
                raise ValueError(
                    f"expected state {expected}; found {existing['processing_status']}"
                )
            conn.execute(
                """INSERT INTO audit_events
                (email_id,event_type,from_status,to_status,actor,details,created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (email_id, target.value, expected, target, actor, details, now),
            )
            return self._row(
                conn.execute("SELECT * FROM emails WHERE id=?", (email_id,)).fetchone()
            )  # type: ignore[return-value]

    def approve(
        self, email_id: int, actor: str, draft: Optional[str]
    ) -> dict[str, Any]:
        return self._transition(
            email_id,
            ProcessingStatus.PENDING_APPROVAL,
            ProcessingStatus.APPROVED,
            actor,
            "Draft approved by human",
            ApprovalStatus.APPROVED,
            draft,
        )

    def reject(
        self, email_id: int, actor: str, reason: Optional[str]
    ) -> dict[str, Any]:
        return self._transition(
            email_id,
            ProcessingStatus.PENDING_APPROVAL,
            ProcessingStatus.REJECTED,
            actor,
            reason,
            ApprovalStatus.REJECTED,
        )

    def escalate(
        self, email_id: int, actor: str, reason: Optional[str]
    ) -> dict[str, Any]:
        current = self.get(email_id)
        if not current:
            raise KeyError(email_id)
        allowed = {
            ProcessingStatus.PENDING_APPROVAL,
            ProcessingStatus.FAILED,
            ProcessingStatus.DELIVERY_UNKNOWN,
        }
        status = ProcessingStatus(current["processing_status"])
        if status not in allowed:
            raise ValueError(f"cannot escalate from {status}")
        return self._transition(
            email_id,
            status,
            ProcessingStatus.ESCALATED,
            actor,
            reason,
            ApprovalStatus.ESCALATED,
        )

    def mark_sent(self, email_id: int, actor: str = "system") -> dict[str, Any]:
        return self._transition(
            email_id,
            ProcessingStatus.APPROVED,
            ProcessingStatus.SENT,
            actor,
            "Delivered to local Mailpit outbox",
            sent_at=utc_now(),
        )

    def mark_delivery_unknown(self, email_id: int, details: str) -> dict[str, Any]:
        return self._transition(
            email_id,
            ProcessingStatus.APPROVED,
            ProcessingStatus.DELIVERY_UNKNOWN,
            "system",
            details,
        )

    def get(self, email_id: int) -> Optional[dict[str, Any]]:
        with self.connect() as conn:
            return self._row(
                conn.execute("SELECT * FROM emails WHERE id=?", (email_id,)).fetchone()
            )

    def list(
        self, filters: Optional[dict[str, str]] = None, limit: int = 200
    ) -> list[dict[str, Any]]:
        filters = filters or {}
        clauses: list[str] = []
        values: list[Any] = []
        allowed = {
            "category",
            "priority",
            "department",
            "approval_status",
            "language",
            "processing_status",
        }
        for key, value in filters.items():
            if key in allowed and value:
                clauses.append(f"{key}=?")
                values.append(value)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        values.append(min(max(limit, 1), 1000))
        with self.connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM emails {where} ORDER BY created_at DESC LIMIT ?", values
            ).fetchall()
            return [self._row(row) for row in rows]  # type: ignore[misc]

    def history(self, email_id: int) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_events WHERE email_id=? ORDER BY created_at, id",
                (email_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def metrics(self) -> dict[str, Any]:
        with self.connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM emails").fetchone()[0]
            pending = conn.execute(
                "SELECT COUNT(*) FROM emails WHERE processing_status='pending_approval'"
            ).fetchone()[0]
            urgent = conn.execute(
                "SELECT COUNT(*) FROM emails WHERE priority='urgent'"
            ).fetchone()[0]
            failed = conn.execute(
                "SELECT COUNT(*) FROM emails WHERE processing_status IN ('failed','delivery_unknown')"
            ).fetchone()[0]
            unauthorized = conn.execute(
                "SELECT COUNT(*) FROM emails WHERE sent_at IS NOT NULL AND approval_status != 'approved'"
            ).fetchone()[0]
            duplicates = conn.execute(
                "SELECT COUNT(*) FROM (SELECT source_message_id FROM emails GROUP BY source_message_id HAVING COUNT(*) > 1)"
            ).fetchone()[0]
            category = dict(
                conn.execute(
                    "SELECT category, COUNT(*) FROM emails WHERE category IS NOT NULL GROUP BY category"
                ).fetchall()
            )
            department = dict(
                conn.execute(
                    "SELECT department, COUNT(*) FROM emails WHERE department IS NOT NULL GROUP BY department"
                ).fetchall()
            )
            return {
                "total_processed": total,
                "pending_approvals": pending,
                "urgent_emails": urgent,
                "failed_processing": failed,
                "unauthorized_sends": unauthorized,
                "duplicate_records": duplicates,
                "category_distribution": category,
                "department_distribution": department,
            }
