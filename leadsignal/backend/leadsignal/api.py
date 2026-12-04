import asyncio
import hmac
import os
import re
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field, StringConstraints

from . import ollama
from .imports import MAX_BYTES, parse_csv
from .models import BUSY_STAGES, Lead, LeadInput, Stage, Status
from .pipeline import Pipeline
from .public_source import ENTITY_ID, Candidate, SourceError, Wikidata, candidate
from .store import DuplicateLead, Store


class StatusUpdate(BaseModel):
    status: Status


class ImportResult(BaseModel):
    imported: int
    duplicates: list[str] = Field(default_factory=list)


class DiscoveryImport(BaseModel):
    ids: list[Annotated[str, StringConstraints(pattern=f"^{ENTITY_ID}$")]] = Field(min_length=1, max_length=15)


class Callback(BaseModel):
    lead_id: int = Field(gt=0)
    attempt: int = Field(gt=0)
    token: str = Field(pattern=r"^[a-f0-9]{64}$")


def create_app(database: Path | None = None, demo: bool | None = None, *, auto: bool = True) -> FastAPI:
    store = Store(database or Path(os.getenv("LEADSIGNAL_DB", "data/leadsignal.db")))
    demo = os.getenv("LEADSIGNAL_DEMO", "1") == "1" if demo is None else demo
    base_url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
    webhook = os.getenv("ACTIVEPIECES_WEBHOOK_URL") or None
    secret = os.getenv("LEADSIGNAL_WORKFLOW_SECRET", "")

    @asynccontextmanager
    async def lifespan(app):
        if webhook and len(secret) < 32:
            raise RuntimeError("Set LEADSIGNAL_WORKFLOW_SECRET to at least 32 characters when using Activepieces.")
        store.initialize(demo)
        store.expire_runs(startup=True)
        async with httpx.AsyncClient(timeout=12, headers={
            "User-Agent": "LeadSignal/0.2 (local lead research; https://www.wikidata.org/wiki/Wikidata:Data_access)",
        }) as client:
            app.state.inference = asyncio.Lock()
            app.state.public = Wikidata(client)
            app.state.pipeline = Pipeline(store, app.state.public, base_url, model, webhook, app.state.inference, secret)
            worker = asyncio.create_task(app.state.pipeline.run())
            try:
                yield
            finally:
                worker.cancel()
                with suppress(asyncio.CancelledError):
                    await worker

    app = FastAPI(title="LeadSignal", version="0.2.0", lifespan=lifespan)

    def require_lead(lead: Lead | None) -> Lead:
        if lead is None:
            raise HTTPException(404, "Lead not found.")
        return lead

    def import_leads(leads: list[LeadInput]) -> ImportResult:
        added, duplicates = store.add(leads, queue=auto, skip_duplicates=True)
        return ImportResult(imported=len(added), duplicates=[lead.company_name for lead in duplicates])

    @app.get("/api/health")
    def health():
        return {"status": "ok", "model": model, "workflow": "activepieces" if webhook else "local"}

    @app.get("/api/leads")
    def list_leads() -> list[Lead]:
        return store.list()

    @app.post("/api/leads", status_code=201)
    def create_lead(payload: LeadInput) -> Lead:
        try:
            added, _ = store.add([payload], queue=auto)
        except DuplicateLead as error:
            raise HTTPException(409, str(error)) from error
        return added[0]

    @app.post("/api/leads/import", status_code=201)
    def import_csv(file: UploadFile = File(...)) -> ImportResult:
        try:
            leads = parse_csv(file.file.read(MAX_BYTES + 1))
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        return import_leads(leads)

    @app.get("/api/discovery")
    async def discover(q: Annotated[str, Query(min_length=2, max_length=100)]) -> list[Candidate]:
        if not re.search(r"[^\W_]{2}", q):
            raise HTTPException(422, "Enter a company or industry keyword.")
        query = " ".join(re.findall(r"[^\W_]+", q))
        try:
            return await app.state.public.discover(query)
        except SourceError as error:
            raise HTTPException(503, str(error)) from error

    @app.post("/api/discovery/import", status_code=201)
    async def import_discovery(payload: DiscoveryImport) -> ImportResult:
        try:
            entities = await app.state.public.entities(list(dict.fromkeys(payload.ids)))
        except SourceError as error:
            raise HTTPException(503, str(error)) from error
        leads = [result for entity in entities.values() if (result := candidate(entity))]
        if len(leads) != len(set(payload.ids)):
            raise HTTPException(422, "One or more selected records no longer have an official website and industry.")
        return import_leads(leads)

    @app.get("/api/leads/{lead_id}")
    def get_lead(lead_id: int) -> Lead:
        return require_lead(store.get(lead_id))

    @app.patch("/api/leads/{lead_id}")
    def update_status(lead_id: int, payload: StatusUpdate) -> Lead:
        return require_lead(store.update_status(lead_id, payload.status))

    @app.post("/api/leads/{lead_id}/process", status_code=202)
    def process(lead_id: int) -> Lead:
        require_lead(store.get(lead_id))
        lead = store.queue(lead_id)
        if lead is None:
            raise HTTPException(409, "This lead already has a workflow in progress.")
        return lead

    @app.post("/api/workflows/callback", status_code=202)
    def callback(payload: Callback):
        pipeline = app.state.pipeline
        if not webhook or not hmac.compare_digest(payload.token, pipeline.token(payload.lead_id, payload.attempt)):
            raise HTTPException(403, "Invalid workflow callback.")
        lead = require_lead(store.get(payload.lead_id))
        if lead.attempts == payload.attempt and lead.pipeline_stage == Stage.AWAITING:
            store.transition(lead, Stage.READY)
        return {"accepted": True}

    @app.post("/api/leads/{lead_id}/analyze")
    async def analyze_lead(lead_id: int) -> Lead:
        lead = require_lead(store.get(lead_id))
        if lead.pipeline_stage in BUSY_STAGES or app.state.inference.locked():
            raise HTTPException(409, "An analysis or workflow is already in progress. Try again shortly.")
        async with app.state.inference:
            try:
                analysis = await ollama.analyze(lead, base_url, model)
            except ollama.InferenceError as error:
                raise HTTPException(503, str(error)) from error
            return require_lead(store.save_analysis(lead.id, analysis))

    return app


app = create_app()
