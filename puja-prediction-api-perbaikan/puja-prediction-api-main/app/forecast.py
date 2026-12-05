"""Prediksi sisa hari stok.

Alur: riwayat pemakaian harian -> seri mingguan -> perkiraan pemakaian minggu depan
-> laju harian -> sisa hari = stok saat ini / laju harian.

Model (harus sama dengan yang dibandingkan di notebook):
    naive       : pemakaian minggu terakhir
    ma4         : rata-rata 4 minggu terakhir (baseline)
    ma8         : rata-rata 8 minggu terakhir
    ses         : exponential smoothing sederhana (statsmodels)
    ets_damped  : exponential smoothing dengan tren teredam (statsmodels)

Jika statsmodels tidak terpasang atau model gagal dilatih, otomatis dipakai ma4.
"""
from __future__ import annotations

import warnings
from datetime import date
from typing import Iterable, NamedTuple, Optional

try:  # statsmodels opsional: tanpa itu hanya naive dan ma4 yang tersedia
    import numpy as np
    from statsmodels.tsa.holtwinters import ExponentialSmoothing, SimpleExpSmoothing

    ADA_STATSMODELS = True
except ImportError:  # pragma: no cover
    ADA_STATSMODELS = False

MIN_MINGGU = 8  # riwayat minimal (minggu) agar prediksi dikeluarkan
# Minimal jumlah minggu yang punya catatan pemakaian > 0. Tanpa ini, beberapa catatan yang
# tersebar di rentang panjang menghasilkan laju mendekati 0 dan sisa hari yang tidak masuk akal.
MIN_MINGGU_BERPEMAKAIAN = 4
# Perkiraan di atas batas ini (hari) dianggap "tanpa pemakaian": stok tidak akan habis dalam waktu dekat.
BATAS_HARI = 365


class Hasil(NamedTuple):
    sisa_hari: Optional[int]
    model: str
    status: str  # "ok" | "data_tidak_cukup" | "tanpa_pemakaian"


def seri_mingguan(
    riwayat: Iterable[tuple[date, float]], acuan: Optional[date] = None
) -> list[float]:
    """Jumlahkan pemakaian per blok 7 hari yang berakhir di `acuan`.

    Blok dihitung mundur dari `acuan` (default: tanggal terakhir di riwayat), jadi
    minggu terakhir tidak pernah parsial. Hari tanpa catatan dihitung 0.
    Urutan hasil: minggu paling lama -> paling baru.
    """
    data = [(t, float(j)) for t, j in riwayat]
    if not data:
        return []
    awal = min(t for t, _ in data)
    akhir = acuan or max(t for t, _ in data)
    n = (akhir - awal).days // 7 + 1
    if n <= 0:
        return []
    y = [0.0] * n
    for t, j in data:
        mundur = (akhir - t).days
        if mundur < 0:  # setelah tanggal acuan: abaikan
            continue
        y[n - 1 - mundur // 7] += j
    return y


def _naive(y):
    return float(y[-1])


def _ma4(y):
    ekor = y[-4:]
    return float(sum(ekor) / len(ekor))


def _ma8(y):
    ekor = y[-8:]
    return float(sum(ekor) / len(ekor))


def _ses(y):
    fit = SimpleExpSmoothing(np.asarray(y, float), initialization_method="estimated").fit()
    return float(np.asarray(fit.forecast(1))[0])


def _ets_damped(y):
    fit = ExponentialSmoothing(
        np.asarray(y, float), trend="add", damped_trend=True, initialization_method="estimated"
    ).fit()
    return float(np.asarray(fit.forecast(1))[0])


MODEL = {"naive": _naive, "ma4": _ma4, "ma8": _ma8, "ses": _ses, "ets_damped": _ets_damped}
BUTUH_STATSMODELS = {"ses", "ets_damped"}


def ramal_mingguan(y: list[float], model: str = "ma4") -> tuple[float, str]:
    """Perkiraan pemakaian minggu depan dan nama model yang benar-benar dipakai."""
    nama = model if model in MODEL else "ma4"
    if nama in BUTUH_STATSMODELS and not ADA_STATSMODELS:
        nama = "ma4"
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            nilai = MODEL[nama](y)
    except Exception:
        nama, nilai = "ma4", _ma4(y)
    return max(nilai, 0.0), nama


def hitung_sisa_hari(
    stok: int,
    riwayat: Iterable[tuple[date, float]],
    model: str = "ma4",
    acuan: Optional[date] = None,
    min_minggu: int = MIN_MINGGU,
    min_minggu_berpemakaian: int = MIN_MINGGU_BERPEMAKAIAN,
    batas_hari: int = BATAS_HARI,
) -> Hasil:
    y = seri_mingguan(riwayat, acuan)
    minggu_berpemakaian = sum(1 for v in y if v > 0)
    # Data kurang jika riwayatnya pendek, atau ada pemakaian tetapi hanya di sedikit minggu.
    # (Jika tidak ada pemakaian sama sekali selama >= min_minggu, itu "tanpa_pemakaian", bukan data kurang.)
    if len(y) < min_minggu or 0 < minggu_berpemakaian < min_minggu_berpemakaian:
        return Hasil(None, "tidak_ada", "data_tidak_cukup")
    per_minggu, dipakai = ramal_mingguan(y, model)
    laju_harian = per_minggu / 7
    if laju_harian <= 1e-9:
        return Hasil(None, dipakai, "tanpa_pemakaian")
    sisa_hari = stok / laju_harian
    if sisa_hari > batas_hari:  # terlalu jauh untuk bermakna
        return Hasil(None, dipakai, "tanpa_pemakaian")
    return Hasil(int(sisa_hari), dipakai, "ok")
