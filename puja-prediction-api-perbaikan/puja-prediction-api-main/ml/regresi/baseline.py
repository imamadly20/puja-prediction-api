"""Pembanding sederhana: rata-rata pemakaian terakhir."""
import numpy as np


def moving_average(latih, n_hari, jendela=28):
    """Ramalan setiap hari = rata-rata `jendela` hari terakhir."""
    return np.repeat(latih.iloc[-jendela:].mean(), n_hari)
