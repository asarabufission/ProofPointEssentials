"""
Standard /acquire endpoint — called by MSP Guardian's acquisition_worker_service.

MSP Guardian sends:
    POST /acquire
    {
        "credentials": {
            "PROOFPOINT_BASE_URL":  "https://us1.proofpointessentials.com",
            "PROOFPOINT_LOGIN_URL": "https://us1.proofpointessentials.com/app/login.php",
            "PROOFPOINT_EMAIL":     "admin@company.com",
            "PROOFPOINT_PASSWORD":  "secret",
            "PROOFPOINT_E_ID":      "113404"
        },
        "parameters": {},
        "dry_run": true     # true  = 5 rows only  (Test Connection)
                            # false = full run      (scheduled job)
    }

Returns:
    {
        "status": "success",
        "message": "...",
        "artifacts": [
            {"step_id": "users_csv",      "format": "json", "rows": [...]},
            {"step_id": "user_licenses",  "format": "json", "rows": [...]},
            {"step_id": "products",       "format": "json", "rows": [...]}
        ],
        "meta": { "e_id": 113404, "dry_run": true, ... }
    }
"""

from typing import Any

from fastapi import APIRouter
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from app.core.logger import logger
from app.core.exceptions import ProofpointAutomationError
from app.services.acquire_adapter import run_acquire

router = APIRouter(tags=["Acquire"])


@router.get("/health")
async def health() -> dict:
    """Liveness check — used by Docker HEALTHCHECK and load balancers."""
    return {"status": "ok"}


class AcquireRequest(BaseModel):
    credentials: dict[str, Any]
    parameters: dict[str, Any] = {}
    dry_run: bool = True


class AcquireResponse(BaseModel):
    status: str
    message: str
    artifacts: list[dict[str, Any]]
    meta: dict[str, Any]


@router.post("/acquire", response_model=AcquireResponse)
async def acquire(body: AcquireRequest) -> AcquireResponse:
    """
    Run the Proofpoint sync and return standardised artifacts.
    Called by MSP Guardian during Test Connection (dry_run=True)
    and scheduled job runs (dry_run=False).
    """
    logger.info(
        "Acquire request received",
        dry_run=body.dry_run,
        has_credentials=bool(body.credentials),
    )

    try:
        result = await run_in_threadpool(
            run_acquire,
            body.credentials,
            body.parameters,
            dry_run=body.dry_run,
        )
    except ProofpointAutomationError as exc:
        logger.error("Acquire failed (automation error)", error=str(exc))
        return AcquireResponse(
            status="error",
            message=str(exc),
            artifacts=[],
            meta={"dry_run": body.dry_run},
        )
    except Exception as exc:
        logger.exception("Acquire failed (unexpected)", error=str(exc))
        return AcquireResponse(
            status="error",
            message=f"Unexpected error: {exc}",
            artifacts=[],
            meta={"dry_run": body.dry_run},
        )

    logger.info(
        "Acquire completed",
        dry_run=body.dry_run,
        artifact_count=len(result.get("artifacts", [])),
    )
    return AcquireResponse(**result)
