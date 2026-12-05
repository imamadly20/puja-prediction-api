import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import pytest

from model_regresi import forecast, MIN_HARI


def seri_contoh(n=200, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2025-08-12", periods=n, freq="D")
    return pd.Series(rng.poisson(0.5, n) * 10.0, index=idx)


def test_panjang_dan_tidak_negatif():
    p = forecast(seri_contoh(), 28, n_estimators=50)
    assert len(p) == 28
    assert (p >= 0).all() and not np.isnan(p).any()


def test_hasil_sama_jika_diulang():
    a = forecast(seri_contoh(), 14, n_estimators=50)
    b = forecast(seri_contoh(), 14, n_estimators=50)
    assert np.allclose(a, b)


def test_data_terlalu_pendek():
    with pytest.raises(ValueError, match="terlalu pendek"):
        forecast(seri_contoh(MIN_HARI - 1), 7, n_estimators=10)


def test_tanggal_bolong_ditolak():
    s = seri_contoh().drop(seri_contoh().index[50])
    with pytest.raises(ValueError, match="tanpa celah"):
        forecast(s, 7, n_estimators=10)
