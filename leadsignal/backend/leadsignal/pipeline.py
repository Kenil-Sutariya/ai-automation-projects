import asyncio
import hmac
import logging

import httpx

from . import ollama
from .models import Lead, Stage
from .outreach import make_draft
from .public_source import SourceError, Wikidata
from .store import DuplicateLead, Store

logger = logging.getLogger(__name__)


class Pipeline:
    def __init__(self, store: Store, public: Wikidata, base_url: str, model: str, webhook: str | None,
                 inference: asyncio.Lock, secret: str):
        self.store = store
        self.public = public
        self.base_url = base_url
        self.model = model
        self.webhook = webhook
        self.inference = inference
        self.secret = secret.encode()

    def token(self, lead_id: int, attempt: int) -> str:
        return hmac.digest(self.secret, f"{lead_id}:{attempt}".encode(), "sha256").hex()

    async def run(self):
        while True:
            try:
                self.store.expire_runs()
                if lead := self.store.next_in_stage(Stage.READY):
                    await self.process(lead)
                    continue
                if lead := self.store.next_in_stage(Stage.QUEUED):
                    if self.webhook:
                        await self.dispatch(lead)
                    else:
                        self.store.transition(lead, Stage.READY)
                    continue
            except Exception:
                logger.exception("Pipeline worker error")
            await asyncio.sleep(0.75)

    async def dispatch(self, queued: Lead):
        lead = self.store.transition(queued, Stage.AWAITING)
        if lead is None:
            return
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(self.webhook, json={
                    "lead_id": lead.id, "attempt": lead.attempts, "token": self.token(lead.id, lead.attempts),
                })
                response.raise_for_status()
        except httpx.HTTPError:
            self.store.transition(lead, Stage.FAILED, "Could not trigger Activepieces. Check the webhook URL and retry.")

    async def process(self, queued: Lead):
        lead = self.store.transition(queued, Stage.ENRICHING)
        if lead is None:
            return
        try:
            values, source = await self.public.enrich(lead)
            lead = self.store.enrich(lead, values, source)
            lead = self.store.transition(lead, Stage.QUALIFYING)
            async with self.inference:
                analysis = await ollama.analyze(lead, self.base_url, self.model)
            lead = self.store.save_analysis(lead.id, analysis)
            lead = self.store.transition(lead, Stage.DRAFTING)
            self.store.finish(lead, make_draft(lead, analysis))
        except (SourceError, DuplicateLead, ollama.InferenceError) as error:
            self.store.transition(lead, Stage.FAILED, str(error))
        except Exception:
            logger.exception("Lead %s processing failed", queued.id)
            current = self.store.get(queued.id)
            if current and current.attempts == queued.attempts:
                self.store.transition(current, Stage.FAILED, "Processing failed unexpectedly. Retry or check the backend log.")
