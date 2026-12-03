"""Ukuran kesalahan dan konversi ramalan menjadi hari stok habis."""
import numpy as np


def mae(aktual, prediksi):
    return float(np.mean(np.abs(np.asarray(aktual) - np.asarray(prediksi))))


def rmse(aktual, prediksi):
    return float(np.sqrt(np.mean((np.asarray(aktual) - np.asarray(prediksi)) ** 2)))


def hari_sampai_habis(prediksi, sisa_stok):
    """Hari ke berapa total ramalan pemakaian mencapai sisa stok.

    Mengembalikan None jika stok belum habis dalam jangkauan ramalan.
    """
    kumulatif = np.cumsum(prediksi)
    idx = np.where(kumulatif >= sisa_stok)[0]
    return int(idx[0]) + 1 if len(idx) else None
