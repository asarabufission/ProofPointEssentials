"""
Production entrypoint for the Proofpoint acquisition worker service.

Exposes two endpoints:
    GET  /health   — liveness probe (Docker HEALTHCHECK + load balancers)
    POST /acquire  — called by MSP Guardian's orchestrator_worker

No database connection. Credentials come from the request body (forwarded
from AWS Secrets Manager by MSP Guardian). The .env file is only used as a
fallback for local standalone testing.

Usage:
    # Standalone (local testing):
    python run_acquire_poc.py

    # Docker (MSP Guardian stack):
    docker compose up proofpoint-worker
"""

from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from app.api.acquire_v1 import router
from app.core.config import settings
from app.core.logger import setup_logging, logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(settings.LOG_LEVEL)
    logger.info("Proofpoint worker listening", port=8001)
    yield
    logger.info("Proofpoint worker shutting down")


app = FastAPI(title="Proofpoint Acquisition Worker", lifespan=lifespan)
app.include_router(router)


if __name__ == "__main__":
    uvicorn.run(
        "run_acquire_poc:app",
        host=settings.APP_HOST,
        port=8001,
        reload=False,
    )
