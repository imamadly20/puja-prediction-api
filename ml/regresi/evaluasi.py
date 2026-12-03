"""Latih, setel, dan uji model regresi Random Forest terhadap baseline.

Cara kerja (tanpa mengintip data uji):
  1. 4 jendela uji x 28 hari terakhir disisihkan sebagai data uji.
  2. Setelan model dipilih HANYA dari 2 jendela validasi sebelum data uji.
  3. Model dengan setelan terpilih diuji pada 4 jendela uji (pengujian bergulir).
  4. Hasil dibandingkan dengan baseline moving average 28 hari.

Jalankan:  python evaluasi.py Data_dummy_stok_obat.xlsx
"""
import argparse
import warnings

import numpy as np
import pandas as pd

from baseline import moving_average
from metrik import hari_sampai_habis, mae, rmse
from model_regresi import forecast
from preprocessing import muat_data, siapkan_seri

warnings.filterwarnings("ignore")

N_HARI = 28
LIPATAN_UJI = 4
LIPATAN_VALIDASI = 2
GRID = [{"min_samples_leaf": m, "max_depth": d} for m in (3, 5, 10, 20) for d in (None, 6)]


def bergulir(seri, fn, n=N_HARI, lipatan=4):
    """Rata-rata MAE dan RMSE pada `lipatan` jendela berturut-turut sepanjang n hari."""
    hasil = []
    for k in range(lipatan, 0, -1):
        akhir = len(seri) - (k - 1) * n
        latih, uji = seri.iloc[: akhir - n], seri.iloc[akhir - n : akhir]
        p = fn(latih, n)
        hasil.append((mae(uji, p), rmse(uji, p)))
    a = np.array(hasil)
    return float(a[:, 0].mean()), float(a[:, 1].mean())


def kelompok(laju):
    return "tinggi" if laju >= 5 else "sedang" if laju >= 1 else "rendah"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--obat", nargs="*", help="nama obat; default semua obat berbentuk tablet")
    ap.add_argument("--keluaran", default="hasil_regresi.csv")
    a = ap.parse_args()

    df = muat_data(a.path)
    if a.obat:
        daftar = a.obat
    else:
        daftar = df[df["Satuan"] == "Tablet"]["Nama Produk"].drop_duplicates().tolist()

    baris, habis = [], []
    for nama in daftar:
        s = siapkan_seri(df, nama)
        sebelum_uji = s.iloc[: -N_HARI * LIPATAN_UJI]

        # 1) setel pada data validasi saja
        skor = []
        for cfg in GRID:
            f = lambda latih, n, cfg=cfg: forecast(latih, n, n_estimators=100, **cfg)
            skor.append((bergulir(sebelum_uji, f, lipatan=LIPATAN_VALIDASI)[0], cfg))
        _, terbaik = min(skor, key=lambda t: t[0])

        # 2) uji sekali pada jendela uji
        f_rf = lambda latih, n: forecast(latih, n, n_estimators=200, **terbaik)
        mae_rf, rmse_rf = bergulir(s, f_rf, lipatan=LIPATAN_UJI)
        mae_ma, rmse_ma = bergulir(s, moving_average, lipatan=LIPATAN_UJI)
        baris.append({
            "obat": nama, "kelompok": kelompok(s.mean()), "laju_per_hari": round(s.mean(), 2),
            "setelan": f"leaf={terbaik['min_samples_leaf']}, depth={terbaik['max_depth']}",
            "MAE_RF": round(mae_rf, 2), "MAE_MA28": round(mae_ma, 2),
            "RMSE_RF": round(rmse_rf, 2), "RMSE_MA28": round(rmse_ma, 2),
            "rasio_MAE": round(mae_rf / mae_ma, 3),
        })

        # 3) contoh: perkiraan hari habis dari sisa stok terakhir di data
        stok = df[df["Nama Produk"] == nama].sort_values("Tanggal")["Sisa"].iloc[-1]
        d = hari_sampai_habis(f_rf(s, N_HARI), stok)
        habis.append({"obat": nama, "sisa_stok_terakhir": int(stok),
                      "perkiraan_habis_dalam_hari": d if d else f">{N_HARI}"})

    hasil = pd.DataFrame(baris)
    hasil.to_csv(a.keluaran, index=False)
    print(hasil.to_string(index=False))
    print("\nRata-rata rasio MAE (RF / MA28) per kelompok (<1 = RF lebih baik):")
    print(hasil.groupby("kelompok")["rasio_MAE"].mean().round(3).to_string())
    print("\nContoh perkiraan hari habis (stok = sisa terakhir di data):")
    print(pd.DataFrame(habis).to_string(index=False))


if __name__ == "__main__":
    main()
