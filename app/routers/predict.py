import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException

from app.forecast import BATAS_HARI, MIN_MINGGU, MIN_MINGGU_BERPEMAKAIAN, hitung_sisa_hari
from app.keamanan import periksa_kunci
from app.schemas import PredictRequest, PredictResponse

router = APIRouter(tags=["prediksi"], dependencies=[Depends(periksa_kunci)])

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
# Bawaan true (perilaku lama): obat di luar daftar ditolak 404. Isi false di model_config.json
# untuk menerima semua obat; jawaban memuat sudah_dievaluasi=false untuk obat di luar daftar.
TOLAK_DI_LUAR_DAFTAR = bool(KONFIG.get("tolak_obat_di_luar_daftar", True))


@router.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    nama = req.nama_obat.strip().lower()
    if OBAT_DIMODELKAN and TOLAK_DI_LUAR_DAFTAR and nama not in OBAT_DIMODELKAN:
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
        min_minggu=KONFIG.get("min_minggu", MIN_MINGGU),
        min_minggu_berpemakaian=KONFIG.get("min_minggu_berpemakaian", MIN_MINGGU_BERPEMAKAIAN),
        batas_hari=KONFIG.get("batas_hari", BATAS_HARI),
    )
    return PredictResponse(
        nama_obat=req.nama_obat,
        perkiraan_sisa_hari=hasil.sisa_hari,
        model=hasil.model,
        status=hasil.status,
        sudah_dievaluasi=nama in OBAT_DIMODELKAN,
    )
