"""Model regresi Random Forest dengan fitur lag untuk meramal pemakaian harian.

Ide: deret waktu diubah menjadi tabel fitur (kemarin, 7 hari lalu, rata-rata
7 dan 28 hari terakhir, hari dalam minggu). Random Forest belajar hubungan
fitur itu dengan pemakaian hari ini. Untuk meramal banyak hari ke depan,
ramalan hari ini dipakai sebagai fitur untuk hari berikutnya (rekursif),
jadi model tidak pernah melihat data masa depan.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

FITUR = ["lag_1", "lag_7", "rata_7", "rata_28", "hari"]
MIN_HARI = 60  # panjang data minimal


def periksa_seri(seri):
    if not isinstance(seri, pd.Series) or not isinstance(seri.index, pd.DatetimeIndex):
        raise ValueError("Input harus pd.Series dengan indeks tanggal.")
    if len(seri) < MIN_HARI:
        raise ValueError(f"Data terlalu pendek: butuh minimal {MIN_HARI} hari, ada {len(seri)}.")
    if seri.isna().any():
        raise ValueError("Data mengandung nilai kosong (NaN).")
    if not (seri.index.to_series().diff().dropna() == pd.Timedelta(days=1)).all():
        raise ValueError("Tanggal harus berurutan harian tanpa celah (isi hari kosong dengan 0).")


def buat_fitur(seri):
    """Tabel fitur. Semua fitur hanya memakai hari SEBELUM hari yang diramal."""
    d = pd.DataFrame({"y": seri})
    d["lag_1"] = d["y"].shift(1)
    d["lag_7"] = d["y"].shift(7)
    d["rata_7"] = d["y"].shift(1).rolling(7).mean()
    d["rata_28"] = d["y"].shift(1).rolling(28).mean()
    d["hari"] = d.index.day_of_week
    return d.dropna()


class ModelRegresiRF:
    def __init__(self, n_estimators=200, min_samples_leaf=5, max_depth=None, random_state=42):
        self.model = RandomForestRegressor(
            n_estimators=n_estimators,
            min_samples_leaf=min_samples_leaf,
            max_depth=max_depth,
            random_state=random_state,
            n_jobs=1,
        )

    def fit(self, seri):
        periksa_seri(seri)
        d = buat_fitur(seri)
        self.model.fit(d[FITUR].to_numpy(), d["y"].to_numpy())
        self.riwayat_ = seri.iloc[-28:].to_numpy(dtype=float)
        self.tanggal_akhir_ = seri.index[-1]
        return self

    def ramal(self, n_hari):
        """Ramal `n_hari` ke depan. Hasil: array tidak negatif sepanjang n_hari."""
        h = list(self.riwayat_)
        tgl = self.tanggal_akhir_
        hasil = []
        for _ in range(n_hari):
            tgl = tgl + pd.Timedelta(days=1)
            x = np.array([[h[-1], h[-7], np.mean(h[-7:]), np.mean(h[-28:]), tgl.day_of_week]])
            p = max(float(self.model.predict(x)[0]), 0.0)
            hasil.append(p)
            h.append(p)  # ramalan menjadi fitur untuk hari berikutnya
        return np.array(hasil)


def forecast(latih, n_hari, **setelan):
    """Bentuk fungsi yang disepakati bersama: forecast(latih, n_hari) -> array."""
    return ModelRegresiRF(**setelan).fit(latih).ramal(n_hari)
