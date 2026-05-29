from typing import Optional

from fastapi import APIRouter, HTTPException
from starlette.concurrency import run_in_threadpool

from app.models.schemas import JobResponse
from app.services.proofpoint_service import ProofpointSyncService
from app.db.database import db
from app.db import queries
from app.core.logger import logger

router = APIRouter(prefix="/proofpoint", tags=["Proofpoint"])


@router.post("/run", response_model=JobResponse)
async def run_proofpoint_job(e_id: Optional[int] = None):
    try:
        service = ProofpointSyncService()
        result = await run_in_threadpool(service.run, e_id)

        ul = result["user_licenses"]
        await db.execute(
            queries.INSERT_USER_LICENSES,
            ul["e_id"],
            ul.get("licenses_count"),
            ul.get("active_billed_count"),
            ul.get("inactive_count"),
        )

        product_rows = [
            (
                p["e_id"],
                p["product_name"],
                p.get("description"),
                p.get("status"),
                p.get("package"),
                p.get("start_date"),
            )
            for p in result["products"]
        ]

        if product_rows:
            await db.executemany(queries.INSERT_PRODUCT, product_rows)

        return JobResponse(
            status="success",
            message="CSV downloaded and license data stored successfully",
            csv_file=result["csv_file"],
            user_licenses=result["user_licenses"],
            products=result["products"],
        )

    except Exception as ex:
        logger.exception("Proofpoint job failed", error=str(ex))
        raise HTTPException(status_code=500, detail=str(ex))