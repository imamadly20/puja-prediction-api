from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.keamanan import periksa_kunci
from app.ringkasan import buat_ringkasan
from app.schemas import RingkasanRequest, RingkasanResponse

router = APIRouter(tags=["ringkasan"], dependencies=[Depends(periksa_kunci)])


@router.post("/ringkasan", response_model=RingkasanResponse)
def ringkasan(req: RingkasanRequest) -> RingkasanResponse:
    hasil = buat_ringkasan(req.model_dump())
    return RingkasanResponse(
        ringkasan=hasil["ringkasan"],
        sumber=hasil["sumber"],
        dibuat_pada=datetime.now(timezone.utc),
    )
