from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class UsageRecord(BaseModel):
    tanggal: date
    jumlah_keluar: int = Field(ge=0)


class PredictRequest(BaseModel):
    nama_obat: str = Field(min_length=1)
    stok_saat_ini: int = Field(ge=0)
    riwayat_pemakaian: list[UsageRecord] = Field(min_length=1)
    # Opsional: tanggal "hari ini" dari sisi pemanggil. Kalau kosong, dipakai tanggal
    # terakhir di riwayat. Isi supaya hari-hari tanpa penjualan terakhir ikut dihitung 0.
    tanggal_acuan: Optional[date] = None


class PredictResponse(BaseModel):
    nama_obat: str
    perkiraan_sisa_hari: Optional[int]  # None jika status bukan "ok"
    model: str
    status: str  # "ok" | "data_tidak_cukup" | "tanpa_pemakaian"
    # True jika obat ini termasuk daftar yang dipakai saat evaluasi model (model_config.json).
    # False berarti model belum pernah diuji pada obat ini (hasilnya tetap dihitung bila diizinkan).
    sudah_dievaluasi: bool = False


class ObatRingkasan(BaseModel):
    nama: str = Field(min_length=1)
    sisa_stok: int = Field(ge=0)
    status: Literal["aman", "menipis", "habis"]  # ditentukan backend, bukan AI
    perkiraan_sisa_hari: Optional[int] = Field(default=None, ge=0)


class RingkasanRequest(BaseModel):
    obat: list[ObatRingkasan] = Field(min_length=1, max_length=200)


class RingkasanResponse(BaseModel):
    ringkasan: str
    sumber: Literal["llm", "templat"]
    dibuat_pada: datetime
