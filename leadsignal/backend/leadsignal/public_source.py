import re
import unicodedata
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ValidationError

from .models import Lead, LeadInput

ENTITY_ID = r"Q[1-9][0-9]{0,15}"


class SourceError(Exception):
    pass


class Candidate(LeadInput):
    source_id: str


def company_key(name: str) -> str:
    return "".join(char for char in unicodedata.normalize("NFKC", name).casefold() if char.isalnum())


def domain(website: str | None) -> str:
    return (urlsplit(website or "").hostname or "").lower().rstrip(".").removeprefix("www.")


def statements(entity: dict, prop: str):
    claims = entity.get("claims", {}).get(prop, [])
    for rank in ("preferred", "normal"):
        for claim in claims:
            if claim.get("rank") == rank:
                value = claim["mainsnak"].get("datavalue")
                if value:
                    yield value["value"]


def candidate(entity: dict) -> Candidate | None:
    name = entity.get("labels", {}).get("en", {}).get("value")
    if not name or not next(statements(entity, "P452"), None):
        return None
    description = entity.get("descriptions", {}).get("en", {}).get("value")
    for website in statements(entity, "P856"):
        try:
            result = Candidate(company_name=name, website=website, description=description, source_id=entity["id"])
        except ValidationError:
            continue
        if domain(result.website):
            return result
    return None


class Wikidata:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client

    async def get(self, **params):
        try:
            response = await self.client.get("https://www.wikidata.org/w/api.php", params={"format": "json", **params})
            response.raise_for_status()
            data = response.json()
            if "error" in data or not isinstance(data, dict):
                raise ValueError("Invalid source response")
            return data
        except (httpx.HTTPError, ValueError) as error:
            raise SourceError("Wikidata is unavailable. Try again shortly.") from error

    async def entities(self, ids: list[str], props="labels|descriptions|claims") -> dict:
        if not ids:
            return {}
        data = await self.get(action="wbgetentities", ids="|".join(ids), languages="en", props=props)
        return data.get("entities", {})

    async def search(self, query: str, *, discovery: bool = True) -> list[dict]:
        if discovery:
            data = await self.get(action="query", list="search", srnamespace=0, srlimit=15,
                                  srsearch=f"{query} haswbstatement:P452")
            ids = [row["title"] for row in data.get("query", {}).get("search", [])]
        else:
            data = await self.get(action="wbsearchentities", search=query, language="en", limit=8)
            ids = [row["id"] for row in data.get("search", [])]
        entities = await self.entities([value for value in ids if re.fullmatch(ENTITY_ID, value)])
        return [entities[value] for value in ids if value in entities]

    async def discover(self, query: str) -> list[Candidate]:
        return [result for entity in await self.search(query) if (result := candidate(entity))]

    async def enrich(self, lead: Lead) -> tuple[dict, str | None]:
        if lead.source_id:
            entities = list((await self.entities([lead.source_id])).values())
        elif domain(lead.website) in {"example.com", "example.org", "example.net"} or domain(lead.website).endswith((".example.com", ".example.org", ".example.net", ".test")):
            return {}, None
        else:
            entities = await self.search(lead.company_name, discovery=False)

        matches = []
        for entity in entities:
            result = candidate(entity)
            if not result:
                continue
            if (lead.source_id or
                (company_key(result.company_name) == company_key(lead.company_name)
                 and (not lead.website or domain(result.website) == domain(lead.website)))):
                matches.append((result, entity))
        if len(matches) != 1:
            return {}, None

        result, entity = matches[0]
        values = result.model_dump(include={"website", "description"}, exclude_none=True)
        if not lead.industry:
            industry_id = next(statements(entity, "P452"), {}).get("id")
            if industry_id:
                industry = (await self.entities([industry_id], props="labels")).get(industry_id, {})
                values["industry"] = industry.get("labels", {}).get("en", {}).get("value")
        if not lead.contact_email:
            for address in statements(entity, "P968"):
                address = address.removeprefix("mailto:")
                if address.rpartition("@")[2].lower() != domain(result.website):
                    continue
                try:
                    values["contact_email"] = LeadInput(company_name=lead.company_name, contact_email=address).contact_email
                    break
                except ValidationError:
                    continue
        return {key: value for key, value in values.items() if value and not getattr(lead, key)}, result.source_id
