FROM ghcr.io/astral-sh/uv:latest AS uv
FROM python:3.12-slim
COPY --from=uv /uv /uvx /usr/local/bin/
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy PYTHONUNBUFFERED=1 \
    SUPPLY_CHAIN_DATA_DIR=/app/data/generated SUPPLY_CHAIN_DB=/app/state/orders.sqlite3
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY src/ ./src/
RUN uv sync --locked --no-editable --no-dev \
    && .venv/bin/python -I -c 'import supply_chain_agent'
COPY data/generated/ ./data/generated/
COPY evaluations/ ./evaluations/
RUN groupadd --system agent && useradd --system --gid agent agent \
    && mkdir -p /app/state /app/reports && chown agent:agent /app/state /app/reports
USER agent
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=5 \
    CMD ["/app/.venv/bin/python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3).close()"]
CMD ["/app/.venv/bin/python", "-m", "uvicorn", "supply_chain_agent.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
