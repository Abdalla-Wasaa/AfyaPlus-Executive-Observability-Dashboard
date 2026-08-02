from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from dashboard.data import get_drift_status
from shared.config import get_settings

router = APIRouter()


@router.get("/api/drift")
async def drift():
    return get_drift_status(get_settings())


@router.get("/drift/reports/{filename}")
async def drift_report(filename: str):
    settings = get_settings()
    # Defensive: only serve exact filenames from inside the reports dir,
    # never an arbitrary path (no directory traversal via ../).
    safe_name = Path(filename).name
    path = settings.drift_monthly_report_dir / safe_name
    if not path.is_file() or path.suffix != ".html":
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(path, media_type="text/html")
