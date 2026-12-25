from __future__ import annotations

from fastapi import APIRouter

from app.schemas.forward_check import ForwardCheckRequest, ForwardCheckResponse
from app.services.fact_check_service import check_forwarded_message

router = APIRouter()


@router.post("", response_model=ForwardCheckResponse)
async def check_forward_endpoint(payload: ForwardCheckRequest):
    """
    Extract up to 3 checkable claims from a forwarded message and check
    published fact-checks using Google Fact Check Tools API.
    """
    return await check_forwarded_message(payload.text)
