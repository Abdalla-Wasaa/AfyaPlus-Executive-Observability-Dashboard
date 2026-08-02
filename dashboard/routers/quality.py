from __future__ import annotations

from fastapi import APIRouter

from dashboard.data import get_quality_matrix
from shared.config import get_settings

router = APIRouter()


@router.get("/api/quality")
async def quality():
    return get_quality_matrix(get_settings())
