from datetime import date
from pydantic import BaseModel, Field


class UsageRecord(BaseModel):
    tanggal: date
    jumlah_keluar: int = Field(ge=0)


class PredictRequest(BaseModel):
    nama_obat: str = Field(min_length=1)
    stok_saat_ini: int = Field(ge=0)
    riwayat_pemakaian: list[UsageRecord] = Field(min_length=1)


class PredictResponse(BaseModel):
    nama_obat: str
    perkiraan_sisa_hari: int
    model: str
    status: str  # "ok" | "contoh"