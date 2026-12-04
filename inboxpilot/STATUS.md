# InboxPilot status

Updated: 2026-12-04

## Progress

- Replaced the former dashboard with a responsive React, TypeScript, Vite, and Tailwind application.
- Added inbox search and filters, email preview, editable AI drafts, approve/reject/escalate controls, analytics, audit history, themes, responsive layouts, and loading/empty/error/toast states.
- Reused the existing FastAPI endpoints and preserved SQLite, n8n, Ollama, Mailpit, approval, spam, and delivery-safety behavior.
- FastAPI serves the production frontend at `/app/`; Vite provides the development server on port 5173.
- Removed the former dashboard implementation and dependency, and added a repository rule prohibiting its reintroduction.
- Added frontend checks to CI.
- Completed publication cleanup, standardized Python and frontend formatting, and replaced the retired dashboard image with two captures from the running React application.

## Verification

- Backend: 21 tests passed with 90% line coverage.
- Frontend: TypeScript, ESLint, 4 Vitest tests, and the Vite production build passed.
- Dependency audit: 0 npm vulnerabilities.
- Source quality: Ruff, ESLint, TypeScript unused-code checks, Docker Compose validation, and n8n JSON validation passed.
- Browser: inbox, search, preview, spam guard, escalation, audit updates, analytics, sidebar, and light/dark themes verified against real API data.

## Pending

- Run Docker-backed n8n and both Mailpit instances when Docker Desktop is available; they were preserved but not changed by this migration.
- Pull an Ollama model and run the optional live-model evaluation; deterministic mock mode remains the verified default.
- Review and publish to GitHub when explicitly authorized; no commit or push was performed during cleanup.
