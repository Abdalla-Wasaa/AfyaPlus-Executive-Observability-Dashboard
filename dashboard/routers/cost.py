from __future__ import annotations

from fastapi import APIRouter

from dashboard.data import get_cost_status
from shared.config import get_settings

router = APIRouter()


@router.get("/api/cost")
async def cost():
    return get_cost_status(get_settings())
