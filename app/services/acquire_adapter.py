"""POC: map ProofpointSyncService output to connector-engine acquire artifacts."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from app.services.proofpoint_service import ProofpointSyncService


def _csv_to_rows(path: Path, *, limit: int | None = None) -> list[dict[str, Any]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if limit is not None:
        return rows[:limit]
    return rows


def run_acquire(
    credentials: dict[str, Any],
    parameters: dict[str, Any] | None = None,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    Run sync and return standardized artifacts for connector-engine worker client.

    Note: ProofpointSyncService still reads connection settings from .env today.
    The credentials dict is echoed in meta for future per-tenant wiring.
    """
    params = parameters or {}
    e_id = params.get("e_id") or credentials.get("PROOFPOINT_E_ID")
    if e_id is None:
        raise ValueError("parameters.e_id or credentials.PROOFPOINT_E_ID is required")

    service = ProofpointSyncService(credentials=credentials)
    result = service.run(int(e_id))

    row_limit = 5 if dry_run else None
    csv_rows: list[dict[str, Any]] = []
    csv_path = result.get("csv_file")
    if csv_path:
        csv_rows = _csv_to_rows(Path(csv_path), limit=row_limit)

    artifacts: list[dict[str, Any]] = []
    if csv_rows:
        artifacts.append(
            {"step_id": "users_csv", "format": "json", "rows": csv_rows}
        )

    ul = result.get("user_licenses")
    if ul:
        artifacts.append(
            {"step_id": "user_licenses", "format": "json", "rows": [ul]}
        )

    products = result.get("products") or []
    if products:
        prod_rows = products[:3] if dry_run else list(products)
        artifacts.append(
            {"step_id": "products", "format": "json", "rows": prod_rows}
        )

    return {
        "status": "success",
        "message": "Acquire completed",
        "artifacts": artifacts,
        "meta": {
            "e_id": int(e_id),
            "csv_file": csv_path,
            "dry_run": dry_run,
            "credential_keys": list(credentials.keys()),
        },
    }
