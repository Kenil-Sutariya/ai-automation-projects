from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from .ai import AIProvider, MockAIProvider, OllamaProvider
from .config import Settings, settings
from .database import Database
from .mailer import LocalMailpitSender
from .schemas import DecisionRequest, EmailIngest
from .service import EmailService


def build_ai(config: Settings) -> AIProvider:
    if config.ai_provider.lower() == "ollama":
        return OllamaProvider(
            config.ollama_url,
            config.ollama_model,
            config.ai_timeout_seconds,
            config.ai_retries,
        )
    return MockAIProvider()


def create_app(config: Settings = settings) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.db = Database(config.db_path)
        app.state.service = EmailService(
            app.state.db,
            build_ai(config),
            LocalMailpitSender(config.outbox_smtp_host, config.outbox_smtp_port),
        )
        yield

    app = FastAPI(
        title="InboxPilot API",
        version="0.1.0",
        description="Local-only human-in-the-loop email automation demo.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    def db() -> Database:
        return app.state.db

    def service() -> EmailService:
        return app.state.service

    @app.get("/health")
    def health(database: Database = Depends(db)) -> dict:
        return {
            "status": "ok",
            "mode": "local-demo",
            "ai_provider": config.ai_provider,
            "model": build_ai(config).model_name,
            "database": str(database.path),
        }

    @app.post("/emails/ingest", status_code=status.HTTP_201_CREATED)
    def ingest_email(
        payload: EmailIngest, email_service: EmailService = Depends(service)
    ):
        record, created = email_service.ingest(payload)
        return {"created": created, "email": record}

    @app.get("/emails")
    def list_emails(
        database: Database = Depends(db),
        category: Optional[str] = None,
        priority: Optional[str] = None,
        department: Optional[str] = None,
        approval_status: Optional[str] = None,
        language: Optional[str] = None,
        processing_status: Optional[str] = None,
        limit: int = Query(default=200, ge=1, le=1000),
    ):
        filters = {
            "category": category,
            "priority": priority,
            "department": department,
            "approval_status": approval_status,
            "language": language,
            "processing_status": processing_status,
        }
        return database.list({k: v for k, v in filters.items() if v}, limit)

    @app.get("/emails/{email_id}")
    def get_email(email_id: int, database: Database = Depends(db)):
        record = database.get(email_id)
        if not record:
            raise HTTPException(404, "email not found")
        record["history"] = database.history(email_id)
        return record

    @app.post("/emails/{email_id}/approve")
    def approve_email(
        email_id: int,
        payload: DecisionRequest,
        email_service: EmailService = Depends(service),
    ):
        try:
            return email_service.approve_and_send(email_id, payload)
        except KeyError:
            raise HTTPException(404, "email not found") from None
        except PermissionError as exc:
            raise HTTPException(403, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/emails/{email_id}/reject")
    def reject_email(
        email_id: int, payload: DecisionRequest, database: Database = Depends(db)
    ):
        try:
            return database.reject(email_id, payload.actor, payload.reason)
        except KeyError:
            raise HTTPException(404, "email not found") from None
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.post("/emails/{email_id}/escalate")
    def escalate_email(
        email_id: int, payload: DecisionRequest, database: Database = Depends(db)
    ):
        try:
            return database.escalate(email_id, payload.actor, payload.reason)
        except KeyError:
            raise HTTPException(404, "email not found") from None
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.get("/metrics")
    def get_metrics(database: Database = Depends(db)):
        return database.metrics()

    frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"

    @app.get("/", include_in_schema=False)
    def frontend_root():
        if frontend_dist.is_dir():
            return RedirectResponse("/app/")
        return {
            "message": "InboxPilot API",
            "frontend": "Run `npm run dev` in frontend/ or build it with `npm run build`.",
        }

    if frontend_dist.is_dir():
        app.mount(
            "/app", StaticFiles(directory=frontend_dist, html=True), name="frontend"
        )

    return app


app = create_app()
