# LeadSignal

LeadSignal is a local workspace for finding organizations, qualifying their fit for process automation, and preparing outreach drafts for review. It uses public Wikidata records for discovery and a local Ollama model for scoring. The workflow runs in FastAPI or starts through self-hosted Activepieces.

## Dashboard

*Lead overview with synthetic demo data.*

![LeadSignal dashboard showing summary metrics, search, filters, and the lead table](docs/screenshots/dashboard.jpg)

*Lead details showing a completed workflow and its automation assessment.*

![Lead details showing a completed workflow and company information](docs/screenshots/lead-details.jpg)

*Outreach draft generated for the same synthetic lead.*

![Automation assessment and outreach draft in the lead details panel](docs/screenshots/outreach-draft.jpg)

## Features

- Add leads manually, import UTF-8 CSV files, or search Wikidata and select records to import. The CSV template is available in the dashboard.
- Detect duplicates by Wikidata ID, normalized website host, or normalized company name when either record lacks a website.
- Enrich missing lead fields from matching Wikidata records and show which fields came from that source.
- Score automation fit from 0 to 100 with Ollama and keep the score separate from the manually set qualification status.
- Track pipeline stages and errors, retry failed runs, and copy personalized outreach drafts for review.

## Technology stack

| Layer | Tools |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui-style components, Lucide |
| Backend and storage | Python, FastAPI, Pydantic, SQLite |
| Public data and inference | Wikidata Action API, Ollama with Qwen2.5 1.5B by default |
| Automation and packaging | Activepieces Community, Docker Compose, Nginx for the containerized frontend |

## Architecture

```mermaid
flowchart LR
    UI[React dashboard] <-->|REST via Vite or Nginx| API[FastAPI]
    API <-->|Leads and workflow state| DB[(SQLite)]
    API <-->|Discovery and enrichment| WD[Wikidata]
    API <-->|Scores and automation opportunities| OL[Ollama]
    API -->|Optional webhook| AP[Activepieces Community]
    AP -->|Signed callback| API
```

`frontend/` contains the dashboard and API client. `backend/leadsignal/` contains the API, persistence, discovery, inference, and workflow modules. `activepieces/` contains the importable workflow.

## Processing workflow

```mermaid
flowchart TD
    Start[Create or import a lead] --> Duplicate{Duplicate?}
    Duplicate -->|Yes| Skip[Report duplicate]
    Duplicate -->|No| Queue[Queue lead in SQLite]
    Retry[Process an existing lead or retry a failed run] --> Queue
    Queue --> Mode{Activepieces configured?}
    Mode -->|Yes| Hook[Trigger Activepieces webhook]
    Hook --> Callback[Validate per-attempt callback token]
    Mode -->|No| Enrich[Enrich blank fields from Wikidata when matched]
    Callback --> Enrich
    Enrich --> Score[Assess automation fit with Ollama]
    Score --> Draft[Build outreach draft from supplied details and assessment]
    Draft --> Done[Save draft and mark complete]
    Hook -.->|Dispatch failure| Failed[Record workflow error]
    Callback -.->|Callback timeout| Failed
    Enrich -.->|Source or duplicate error| Failed
    Score -.->|Inference error| Failed
    Failed --> Retry
```

## Setup

### Run locally

Install Python 3.12, Node.js 22.12 or later, and Ollama. On Apple Silicon, run Ollama natively for Metal acceleration. From separate terminals, start Ollama, the API, and the frontend.

```sh
ollama serve
```

```sh
ollama pull qwen2.5:1.5b
python3.12 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/uvicorn --app-dir backend leadsignal.api:app --port 8002
```

```sh
cd frontend
npm ci
npm run dev
```

Open the [dashboard](http://127.0.0.1:5174) or [interactive API docs](http://127.0.0.1:8002/docs). Native runs use `data/leadsignal.db`. Demo data is seeded by default. Set `LEADSIGNAL_DEMO=0` before first launch for an empty database.

### Run with Docker Compose and Activepieces

Keep native Ollama running with the model pulled. Stop the native API and frontend first if they are using the default ports. Compose uses a separate named SQLite volume and connects to Ollama through `host.docker.internal` by default.

1. Copy [.env.example](.env.example) to `.env`. Generate separate values for `AP_JWT_SECRET` and `LEADSIGNAL_WORKFLOW_SECRET` with `openssl rand -hex 32`. Generate `AP_ENCRYPTION_KEY` with `openssl rand -hex 16`.
2. Run `docker compose --profile automation up -d --build`. The profile starts Activepieces with PGLite and a single worker. First startup may take a minute.
3. Open [Activepieces](http://127.0.0.1:8082), create the local admin account, import [the LeadSignal flow](activepieces/lead-processing.json), and publish it.
4. Save the trigger's live webhook URL in `ACTIVEPIECES_WEBHOOK_URL` in `.env`, replacing `127.0.0.1` with `activepieces`. Run `docker compose --profile automation up -d backend`.
5. Check the [API health response](http://127.0.0.1:8002/api/health) for `"workflow": "activepieces"`. Create or process a lead and check its stage in LeadSignal and its run in Activepieces.

For Compose with local processing, run `docker compose up -d --build` with `ACTIVEPIECES_WEBHOOK_URL` unset.

## Usage and limitations

Create a lead with a business description, import a CSV, or choose **Discover** to preview and import Wikidata results. New leads enter the pipeline automatically. Open a lead to review its score, change its qualification status, copy its draft, or retry a failed run.

- CSV imports require `company_name` and accept up to 1 MB and 1,000 leads. A validation error cancels the import and identifies the affected line when possible.
- Discovery requires a Wikidata industry statement and an official website. Enrichment depends on source coverage. Email is added only when listed by Wikidata and its domain matches the official website. Missing contact information stays blank.
- Scores and drafts depend on the supplied evidence and model output. Review both before acting. Outreach is draft-only and has no sending integration.
- LeadSignal is designed for local, single-instance use. It processes one lead at a time and has no user authentication. Keep the API private.

## Checks

From the repository root, with the backend dependencies installed:

```sh
PYTHONPATH=backend .venv/bin/python -m unittest discover -s backend/tests -v
cd frontend && npm ci && npm run build
```
