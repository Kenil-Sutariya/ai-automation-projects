# Environment audit — 2026-12-03

## Observed

| Item | Result |
| --- | --- |
| Host | Apple Silicon (`arm64`), macOS/Darwin |
| Memory | 8 GB installed (user-provided; `sysctl` was sandbox-blocked) |
| Disk | 16 GiB free in the workspace volume at inspection time |
| Git | 2.53.0 |
| Python | Apple Python 3.9.6 selected by `/usr/bin/python3`; Homebrew Python also exists |
| Docker CLI | 29.6.1 |
| Docker Compose | v5.3.0 |
| Ollama CLI | 0.40.13; daemon reachable, no complete models installed |
| Ports | 5678, 8025, 1025, 8026, 1026, 11434, 8000, and 5173 were free |
| Target folder | Empty and not previously a Git repository |

The host-level Docker check confirmed that Docker Desktop's daemon was stopped. Ollama responded successfully, but its model inventory was empty. A `qwen2.5:3b` pull was attempted and stopped at roughly 89 MB of 1.9 GB after the transfer estimate fluctuated between several minutes and more than an hour; Ollama can resume it later. The project does not claim that container startup, workflow import, live Ollama inference, or SMTP delivery was verified in this environment.

## Compatibility choices

- Native Ollama uses Apple Silicon acceleration while Docker memory remains available to n8n and two small Mailpit instances.
- Docker services have memory limits appropriate for an 8 GB machine.
- All published ports bind to `127.0.0.1`; containers reach native FastAPI using `host.docker.internal`.
- Official multi-architecture images are pinned. Docker Desktop supports Apple Silicon; Rosetta is not required for these images.
- Python code supports 3.9+ because the selected Apple Command Line Tools interpreter was 3.9.6.

## Documentation checked

- [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- [Mailpit REST API v1](https://mailpit.axllent.org/docs/api-v1/)
- [Mailpit Docker images](https://mailpit.axllent.org/docs/install/docker/)
- [n8n Docker installation](https://docs.n8n.io/hosting/installation/docker/)
- [n8n Schedule Trigger](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.scheduletrigger/)
- [n8n HTTP Request node](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)
- [Docker Desktop networking](https://docs.docker.com/desktop/features/networking/networking-how-tos/)
