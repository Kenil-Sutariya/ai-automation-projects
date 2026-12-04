# InboxPilot

InboxPilot is a local, human-in-the-loop email automation system. It ingests synthetic messages from Mailpit, classifies them with Ollama or a deterministic offline provider, routes them by business rule, and presents editable response drafts in a React application. FastAPI enforces every approval and delivery decision; the browser is never the security boundary.

This repository is a local demonstration. Use synthetic data only. Do not connect real mailboxes or configure an external SMTP relay.

## Problem statement

Shared inboxes mix support, sales, finance, complaints, scheduling requests, and spam. Automating replies without review creates operational and security risk. InboxPilot demonstrates a safer pattern: AI assists with classification and drafting, while a human retains control of every outbound message and the backend records a complete audit trail.

## Key features

- English and German email processing across eight categories and four priority levels
- Structured Ollama output validated against a Pydantic JSON schema
- Deterministic mock provider for repeatable offline development and CI
- Idempotent SQLite ingestion with an explicit processing state machine
- Backend-enforced approve, reject, and escalate actions with editable drafts
- Spam blocking, duplicate protection, and ambiguous-delivery handling
- Separate inbound and outbound Mailpit instances with no external relay
- Importable n8n polling workflow, inactive by default
- Responsive React inbox, filters, preview, analytics, history, themes, and UI states
- Backend and frontend automated tests in GitHub Actions

## Technology stack

| Area | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS, shadcn/ui patterns, Lucide, Recharts |
| Backend | Python, FastAPI, Pydantic, SQLite, Uvicorn |
| Automation and AI | n8n Community Edition, Ollama, deterministic mock provider |
| Local email sandbox | Mailpit, SMTP |
| Testing and tooling | Pytest, Vitest, Testing Library, ESLint, Docker Compose, GitHub Actions |

## System architecture

```mermaid
flowchart LR
    Generator[Synthetic email generator] -->|SMTP :1025| Inbox[Mailpit inbox]
    N8N[n8n poller] -->|REST API| Inbox
    N8N -->|POST /emails/ingest| API[FastAPI]
    API --> Provider{AI provider}
    Provider -->|default| Mock[Deterministic mock]
    Provider -->|optional| Ollama[Local Ollama]
    API <--> DB[(SQLite and audit history)]
    Reviewer[Human reviewer] --> Web[React application]
    Web <--> API
    API -->|approved messages only| Outbox[Mailpit outbox :1026]
```

The two Mailpit instances keep generated replies out of the inbound polling loop. All services bind to loopback addresses, and the backend rejects non-local SMTP targets.

## Email automation workflow

```mermaid
flowchart TD
    A[Message arrives in Mailpit] --> B[n8n polls inbox]
    B --> C[FastAPI validates and deduplicates]
    C -->|existing source ID| D[Return existing record]
    C -->|new message| E[Classify and draft]
    E --> F[Apply deterministic department routing]
    F --> G[Store pending approval and audit event]
    G --> H{Human decision}
    H -->|Reject| I[Record rejection; send nothing]
    H -->|Escalate| J[Record escalation; send nothing]
    H -->|Approve| K{Backend safety checks}
    K -->|spam or invalid draft| L[Block delivery]
    K -->|valid| M[Send to local Mailpit outbox]
    M -->|confirmed| N[Mark sent]
    M -->|uncertain outcome| O[Mark delivery unknown; do not retry]
```

## Installation

Prerequisites:

- Python 3.9 or newer
- Node.js 24 or newer
- Docker Desktop with Docker Compose
- Optional: Ollama with `qwen2.5:3b`

```bash
git clone https://github.com/Kenil-Sutariya/ai-automation-projects.git
cd ai-automation-projects/inboxpilot
cp .env.example .env

python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt

cd frontend
npm ci
npm run build
cd ..
```

Replace the placeholder `N8N_ENCRYPTION_KEY` in `.env` with a long random local value, then start the sandbox services and API:

```bash
docker compose up -d
INBOXPILOT_AI_PROVIDER=mock .venv/bin/python run_api.py
```

Open the application at <http://127.0.0.1:8000/app/> and the API documentation at <http://127.0.0.1:8000/docs>.

### Seed and process test messages

```bash
.venv/bin/python -m scripts.send_test_emails
```

Import `n8n/inboxpilot-workflow.json` in n8n at <http://127.0.0.1:5678>, keep it inactive initially, and run its manual trigger. As a direct fallback, ingest from Mailpit without n8n:

```bash
.venv/bin/python -m scripts.ingest_mailpit
```

Local service URLs:

| Service | URL |
| --- | --- |
| InboxPilot | <http://127.0.0.1:8000/app/> |
| FastAPI docs | <http://127.0.0.1:8000/docs> |
| n8n | <http://127.0.0.1:5678> |
| Incoming Mailpit | <http://127.0.0.1:8025> |
| Approved-reply outbox | <http://127.0.0.1:8026> |

### Frontend development

Run the API on port 8000, then start Vite in another terminal:

```bash
cd frontend
npm run dev
```

Vite serves the development application at <http://127.0.0.1:5173> and calls the existing FastAPI endpoints.

### Ollama mode

```bash
ollama serve
ollama pull qwen2.5:3b
INBOXPILOT_AI_PROVIDER=ollama \
INBOXPILOT_OLLAMA_MODEL=qwen2.5:3b \
.venv/bin/python run_api.py
```

The Ollama client uses temperature zero, a bounded timeout, one limited retry, and Pydantic validation. Invalid model output is stored as a failed record for manual review.

## Screenshots

Desktop inbox with the deterministic demo dataset:

![InboxPilot desktop inbox](docs/screenshots/inbox.png)

Responsive inbox view:

![InboxPilot responsive inbox](docs/screenshots/mobile-inbox.png)

Both screenshots were captured from the running React application backed by the local FastAPI API and seeded SQLite data.

## Testing and verified results

Run the complete local checks:

```bash
.venv/bin/python -m pytest --cov=inboxpilot --cov-report=term-missing
.venv/bin/python -m scripts.evaluate --provider mock

cd frontend
npm run typecheck
npm run lint
npm test -- --run
npm run build
npm audit --audit-level=high
```

Last verified on 2026-12-04:

| Check | Result |
| --- | ---: |
| Backend tests | 21 passed |
| Backend line coverage | 90% |
| Frontend tests | 4 passed |
| TypeScript, ESLint, production build | Passed |
| npm audit | 0 vulnerabilities |
| Synthetic evaluation messages | 40 |
| Mock category accuracy | 100% |
| Mock macro F1 | 1.000 |
| JSON validation success | 100% |
| Duplicate records | 0 |
| Unauthorized sends | 0 |

The evaluation uses a deterministic keyword provider on a purpose-built synthetic dataset. It verifies repeatability and routing behavior, not real-world model quality. Detailed results are stored in `docs/evaluation-results.json`.

## Security model

- Email bodies are treated as untrusted data and cannot authorize actions or tools.
- The API enforces approval, spam blocking, state transitions, and local SMTP restrictions.
- A unique source-message constraint prevents duplicate ingestion.
- Ambiguous SMTP outcomes move to `delivery_unknown` and are never retried blindly.
- The project has no authentication; loopback binding is a local demo control, not production access control.

## Known limitations

- Docker-backed n8n, Mailpit networking, and local SMTP delivery require Docker Desktop and were not part of the final automated test run.
- Live Ollama evaluation was not completed because no model was installed during verification.
- The mock classifier intentionally fits the synthetic evaluation vocabulary.
- Attachments, robust HTML normalization, thread reconstruction, authentication, and concurrency load testing are out of scope.
- SQLite and synchronous processing suit a local demonstration, not a production shared inbox.

Additional repository metadata is in [`docs/portfolio.md`](docs/portfolio.md). The observed local environment is documented in [`docs/environment-audit.md`](docs/environment-audit.md).
