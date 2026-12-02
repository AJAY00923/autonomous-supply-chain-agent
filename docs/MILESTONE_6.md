# Deployment and continuous integration

Docker runs the offline FastAPI demo as a non-root user. Compose binds the published port to localhost and persists orders in a named volume. No API keys are needed. The Dockerfile consumes the checked-in uv.lock using `--locked`; it deliberately uses a non-editable package installation. Base image tags and action major versions are not digest-pinned; this is a reproducible dependency setup, not a bit-for-bit reproducible image or hardened production deployment.

```bash
docker compose up --build -d
docker compose ps
curl --fail http://127.0.0.1:8000/health
python3 scripts/smoke_api.py # fresh database only; creates one simulated approved order
docker compose down
```

Open http://127.0.0.1:8000/docs. If port 8000 is in use, stop your previous Uvicorn process first. `docker compose down` retains the volume. Only if you intentionally want to discard all container demo orders, run `docker compose down -v`. The volume is independent of the host CLI database.

GitHub Actions runs the installed-package import, pytest, offline evaluation, and container build plus HTTP workflow smoke test. The offline evaluation reports are available as a workflow artifact. No secrets are needed. CI is configured, not claimed passing until GitHub executes it. Docker was unavailable in the patch author's execution environment; container verification must be performed on the developer's machine or CI. The HTTP smoke script was exercised separately against a local Uvicorn process.

The API is not authenticated, and the container does not make it production-ready. Keep the local port binding. Live model inference remains a separate optional CLI path; no live benchmark has been executed.
