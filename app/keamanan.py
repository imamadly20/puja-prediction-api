"""Kunci akses opsional untuk endpoint prediksi.

Jika variabel lingkungan API_KEY diisi, setiap permintaan ke /predict wajib menyertakan
header `X-API-Key` dengan nilai yang sama. Jika kosong, API terbuka (cocok untuk data dummy).
/health tidak dilindungi supaya pemeriksaan kesehatan dari layanan hosting tetap berjalan.
"""
import os
import secrets
from typing import Optional

from fastapi import Header, HTTPException


def periksa_kunci(x_api_key: Optional[str] = Header(default=None)) -> None:
    kunci = os.getenv("API_KEY", "")
    if not kunci:
        return
    if x_api_key is None or not secrets.compare_digest(x_api_key, kunci):
        raise HTTPException(status_code=401, detail="Kunci akses tidak valid.")
