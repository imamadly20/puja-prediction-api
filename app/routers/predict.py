import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.forecast import hitung_sisa_hari
from app.schemas import PredictRequest, PredictResponse

router = APIRouter(tags=["prediksi"])

# model_config.json dibuat oleh notebook (model terpilih + daftar obat yang dimodelkan).
KONFIG_PATH = Path(__file__).resolve().parent.parent / "model_config.json"


def muat_konfig() -> dict:
    try:
        with open(KONFIG_PATH, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"model": "ma4", "obat": []}


KONFIG = muat_konfig()
# Daftar kosong = semua obat diterima (tanpa pembatasan).
OBAT_DIMODELKAN = {n.strip().lower() for n in KONFIG.get("obat", [])}


@router.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    nama = req.nama_obat.strip().lower()
    if OBAT_DIMODELKAN and nama not in OBAT_DIMODELKAN:
        raise HTTPException(
            status_code=404,
            detail=f"Obat '{req.nama_obat}' belum tersedia untuk prediksi.",
        )

    riwayat = [(r.tanggal, r.jumlah_keluar) for r in req.riwayat_pemakaian]
    hasil = hitung_sisa_hari(
        req.stok_saat_ini,
        riwayat,
        model=KONFIG.get("model", "ma4"),
        acuan=req.tanggal_acuan,
    )
    return PredictResponse(
        nama_obat=req.nama_obat,
        perkiraan_sisa_hari=hasil.sisa_hari,
        model=hasil.model,
        status=hasil.status,
    )
