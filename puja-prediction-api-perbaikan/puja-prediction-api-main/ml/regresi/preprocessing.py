"""Menyiapkan data: memuat berkas DS dan mengubahnya jadi deret harian per obat."""
import pandas as pd


def muat_data(path):
    """Gabungkan semua sheet (satu sheet per obat) menjadi satu tabel."""
    x = pd.ExcelFile(path)
    df = pd.concat([x.parse(s) for s in x.sheet_names], ignore_index=True)
    df["Tanggal"] = pd.to_datetime(df["Tanggal"])
    df["Satuan"] = df["Satuan"].replace({"Tab": "Tablet"})  # seragamkan satuan
    return df


def siapkan_seri(df, nama_produk):
    """Total barang keluar per hari untuk satu obat.

    Hari tanpa penjualan diisi 0 (bukan dibuang), supaya model tahu
    bahwa tidak laku di hari itu adalah hal biasa.
    """
    d = df[df["Nama Produk"] == nama_produk]
    if d.empty:
        raise ValueError(f"Obat '{nama_produk}' tidak ada di data.")
    per_hari = d.groupby("Tanggal")["Keluar"].sum()
    rentang = pd.date_range(per_hari.index.min(), per_hari.index.max(), freq="D")
    return per_hari.reindex(rentang, fill_value=0).astype(float)
