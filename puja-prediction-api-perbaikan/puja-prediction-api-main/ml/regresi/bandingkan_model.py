"""Bandingkan semua model dengan SATU protokol (protokol evaluasi.py milik tim regresi).

Protokol: deret harian per obat; 4 jendela uji x 28 hari terakhir (pengujian bergulir, sama dengan
evaluasi.py); semua model berbentuk forecast(latih, n_hari) -> array n_hari angka >= 0.

Model:
    naive7      rata-rata 7 hari terakhir (pembanding paling sederhana)
    ma28        moving average 28 hari = baseline tim (setara ma4 mingguan)
    ma56        moving average 56 hari (setara ma8 mingguan)
    ses         exponential smoothing sederhana pada total mingguan (statsmodels)
    ets_damped  exponential smoothing tren teredam pada total mingguan (statsmodels)
    rf          Random Forest berfitur lag (model_regresi.py), disetel hanya pada data validasi

Metrik (rata-rata antar obat):
    MAE, RMSE            kesalahan ramalan harian
    galat_total28        |jumlah ramalan 28 hari - jumlah aktual 28 hari|; ini yang menentukan
                         perkiraan "stok habis dalam berapa hari"
    rasio_*              metrik model / metrik ma28 per obat, lalu dirata-rata (< 1 = lebih baik dari baseline)

Jalankan dari folder yang berisi baseline.py, evaluasi.py, metrik.py, model_regresi.py, preprocessing.py:
    python bandingkan_model.py "Data dummy stok obat.xlsx"            # 8 obat tablet (seperti evaluasi.py)
    python bandingkan_model.py "Data dummy stok obat.xlsx" --semua    # semua obat, termasuk sirup
"""
import argparse
import warnings

import numpy as np
import pandas as pd

from baseline import moving_average
from evaluasi import GRID, LIPATAN_UJI, LIPATAN_VALIDASI, N_HARI, bergulir
from metrik import mae, rmse
from model_regresi import forecast as forecast_rf
from preprocessing import muat_data, siapkan_seri

try:  # statsmodels opsional: tanpa itu ses dan ets_damped dilewati
    from statsmodels.tsa.holtwinters import ExponentialSmoothing, SimpleExpSmoothing

    ADA_STATSMODELS = True
except ImportError:
    ADA_STATSMODELS = False

warnings.filterwarnings("ignore")

GAGAL = {"ses": 0, "ets_damped": 0}  # berapa kali model gagal dilatih lalu diganti ma28


def _mingguan(latih):
    """Total per blok 7 hari, dihitung mundur dari hari terakhir (blok terakhir tidak parsial)."""
    v = latih.to_numpy(dtype=float)
    n = len(v) // 7
    return v[len(v) - 7 * n :].reshape(n, 7).sum(axis=1)


def _harian(per_minggu, n_hari):
    per_minggu = np.maximum(np.asarray(per_minggu, float), 0.0)
    return np.repeat(per_minggu / 7.0, 7)[:n_hari]


def naive7(latih, n_hari):
    return np.repeat(latih.iloc[-7:].mean(), n_hari)


def ma56(latih, n_hari):
    return np.repeat(latih.iloc[-56:].mean(), n_hari)


def ses(latih, n_hari):
    try:
        fit = SimpleExpSmoothing(_mingguan(latih), initialization_method="estimated").fit()
        return _harian(np.asarray(fit.forecast(-(-n_hari // 7))), n_hari)
    except Exception:
        GAGAL["ses"] += 1
        return moving_average(latih, n_hari)


def ets_damped(latih, n_hari):
    try:
        fit = ExponentialSmoothing(
            _mingguan(latih), trend="add", damped_trend=True, initialization_method="estimated"
        ).fit()
        return _harian(np.asarray(fit.forecast(-(-n_hari // 7))), n_hari)
    except Exception:
        GAGAL["ets_damped"] += 1
        return moving_average(latih, n_hari)


def bergulir_penuh(seri, fn, n=N_HARI, lipatan=LIPATAN_UJI):
    """Jendela yang sama dengan evaluasi.bergulir; mengembalikan (MAE, RMSE, galat total n hari)."""
    m, r, t = [], [], []
    for k in range(lipatan, 0, -1):
        akhir = len(seri) - (k - 1) * n
        latih, uji = seri.iloc[: akhir - n], seri.iloc[akhir - n : akhir]
        p = np.asarray(fn(latih, n), float)
        m.append(mae(uji, p))
        r.append(rmse(uji, p))
        t.append(abs(float(p.sum()) - float(uji.sum())))
    return float(np.mean(m)), float(np.mean(r)), float(np.mean(t))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--semua", action="store_true", help="semua obat (default: hanya tablet, seperti evaluasi.py)")
    ap.add_argument("--keluaran", default="hasil_perbandingan.csv")
    a = ap.parse_args()

    df = muat_data(a.path)
    if a.semua:
        daftar = df["Nama Produk"].drop_duplicates().tolist()
    else:
        daftar = df[df["Satuan"] == "Tablet"]["Nama Produk"].drop_duplicates().tolist()

    fns = {"naive7": naive7, "ma28": moving_average, "ma56": ma56}
    if ADA_STATSMODELS:
        fns.update({"ses": ses, "ets_damped": ets_damped})
    else:
        print("PERHATIAN: statsmodels tidak terpasang, ses dan ets_damped dilewati.\n")

    baris = []
    for nama in daftar:
        s = siapkan_seri(df, nama)
        sebelum_uji = s.iloc[: -N_HARI * LIPATAN_UJI]

        # Random Forest: setelan dipilih HANYA dari jendela validasi sebelum data uji (seperti evaluasi.py)
        skor = []
        for cfg in GRID:
            f = lambda latih, n, cfg=cfg: forecast_rf(latih, n, n_estimators=100, **cfg)
            skor.append((bergulir(sebelum_uji, f, lipatan=LIPATAN_VALIDASI)[0], cfg))
        terbaik = min(skor, key=lambda t: t[0])[1]

        semua = dict(fns)
        semua["rf"] = lambda latih, n: forecast_rf(latih, n, n_estimators=200, **terbaik)
        hasil = {m: bergulir_penuh(s, fn) for m, fn in semua.items()}
        dasar = hasil["ma28"]
        for m, (mae_, rmse_, total_) in hasil.items():
            baris.append({
                "obat": nama, "model": m, "MAE": mae_, "RMSE": rmse_, "galat_total28": total_,
                "rasio_MAE": mae_ / dasar[0], "rasio_RMSE": rmse_ / dasar[1],
                "rasio_total28": total_ / dasar[2] if dasar[2] > 0 else np.nan,
            })

    tabel = pd.DataFrame(baris)
    tabel.round(4).to_csv(a.keluaran, index=False)

    urutan = [m for m in ["naive7", "ma28", "ma56", "ses", "ets_damped", "rf"] if m in set(tabel["model"])]
    ringkas = tabel.groupby("model").mean(numeric_only=True).loc[urutan]
    print(f"Obat dievaluasi: {len(daftar)} | jendela uji: {LIPATAN_UJI} x {N_HARI} hari | baseline = ma28")
    print("(MAE, RMSE, galat_total28 = rata-rata antar obat berskala beda; rasio_* lebih adil, < 1 = lebih baik dari ma28)\n")
    print(ringkas[["rasio_MAE", "rasio_RMSE", "rasio_total28", "MAE", "RMSE", "galat_total28"]].round(3).to_string())

    for kolom in ("MAE", "galat_total28"):
        menang = tabel.loc[tabel.groupby("obat")[kolom].idxmin(), "model"].value_counts()
        print(f"\nJumlah obat dengan {kolom} terendah per model:")
        print(menang.reindex(urutan).fillna(0).astype(int).to_string())

    print("\nrasio_MAE per obat (< 1 = lebih baik dari ma28):")
    print(tabel.pivot(index="obat", columns="model", values="rasio_MAE")[urutan].round(2).to_string())
    if ADA_STATSMODELS:
        print("\nKegagalan pelatihan (diganti ma28):", GAGAL, "(harus 0 agar hasil ses/ets_damped valid)")
    print(f"\nTabel lengkap per obat disimpan ke {a.keluaran}")


if __name__ == "__main__":
    main()
