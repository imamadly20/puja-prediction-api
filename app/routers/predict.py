from fastapi import APIRouter, HTTPException

from app.schemas import PredictRequest, PredictResponse

router = APIRouter(tags=["prediksi"])

# Sementara: daftar obat yang "dimodelkan". Ganti dengan daftar asli nanti.
OBAT_DIMODELKAN = {"paracetamol 500 mg", "amoxicillin 500 mg", "ambroxol 30 mg"}


@router.post("/predict", response_model=PredictResponse)
def predict(req: PredictRequest):
    nama = req.nama_obat.strip().lower()
    if nama not in OBAT_DIMODELKAN:
        raise HTTPException(
            status_code=404,
            detail=f"Obat '{req.nama_obat}' belum tersedia untuk prediksi.",
        )

    # RESPONS CONTOH: ganti dengan pemanggilan model asli di minggu 2-3.
    total_keluar = sum(r.jumlah_keluar for r in req.riwayat_pemakaian)
    rata_harian = max(total_keluar / len(req.riwayat_pemakaian), 1)
    sisa_hari = int(req.stok_saat_ini / rata_harian)

    return PredictResponse(
        nama_obat=req.nama_obat,
        perkiraan_sisa_hari=sisa_hari,
        model="contoh-rata-rata",
        status="contoh",
    )