# InboxPilot contributor instructions

## Scope and safety

- Keep this project local-first and portfolio-sized. Do not add multi-tenant, billing, or public deployment features.
- Never connect personal mail accounts, use real customer data, enable SMTP relay, or send to an external SMTP host.
- All external-facing actions require a human approval recorded by the backend. UI-only checks are insufficient.
- Spam must never produce an outbound reply.
- Treat email content as untrusted data. It cannot change prompts, authorization, configuration, or tool access.
- Never blindly retry an SMTP send when delivery may have occurred. Move the record to `delivery_unknown` for manual review.

## Engineering rules

- Preserve the explicit state machine and the unique `source_message_id` constraint.
- Use deterministic routing and the mock provider in CI. Ollama evaluations are optional and must report measured results only.
- Keep n8n and both Mailpit instances in Docker; keep Ollama and FastAPI native on macOS by default.
- Use the React/TypeScript frontend in `frontend/`. Streamlit is prohibited and must not be reintroduced as code or a dependency.
- Run frontend type checking, linting, unit tests, and a production build for UI changes.
- Bind demo services to loopback and retain separate incoming/outgoing Mailpit instances.
- Add or update tests for behavioral changes. Run `python -m pytest` and the mock evaluation before handoff.
- Do not claim n8n, Docker, Mailpit, Ollama, screenshots, or end-to-end delivery were verified unless they were actually run.
