# Model Regresi Random Forest (prediksi pemakaian obat harian)

Meramal pemakaian obat per hari untuk 28 hari ke depan, lalu mengubahnya menjadi
perkiraan "stok habis dalam berapa hari". Ini bagian model regresi dari perbandingan
dengan model deret waktu (ETS/ARIMA).

## Isi

| Berkas | Fungsi |
|---|---|
| `preprocessing.py` | Memuat berkas DS (satu sheet per obat) dan membuat deret harian per obat, hari tanpa penjualan = 0 |
| `metrik.py` | `mae`, `rmse`, `hari_sampai_habis` |
| `baseline.py` | Moving average 28 hari sebagai pembanding |
| `model_regresi.py` | Model Random Forest dengan fitur lag, fungsi `forecast(latih, n_hari)` |
| `evaluasi.py` | Menyetel, menguji, dan membandingkan dengan baseline |
| `tests/` | Pengujian otomatis |

## Menjalankan

```bash
pip install -r requirements.txt
python -m pytest
python evaluasi.py Data_dummy_stok_obat.xlsx
```

Hasilnya dicetak dan disimpan ke `hasil_regresi.csv`. Evaluasi memakai sekitar 40 detik untuk 8 obat tablet.

## Cara kerja model

Deret waktu diubah menjadi tabel fitur, dan semua fitur hanya memakai hari **sebelum** hari yang diramal:

| Fitur | Arti |
|---|---|
| `lag_1` | pemakaian kemarin |
| `lag_7` | pemakaian 7 hari lalu |
| `rata_7`, `rata_28` | rata-rata pemakaian 7 dan 28 hari terakhir |
| `hari` | hari dalam minggu |

Untuk meramal 28 hari, ramalan hari ini dipakai sebagai fitur untuk hari berikutnya (rekursif).
Model tidak pernah melihat data masa depan.

## Cara menguji (tanpa mengintip data uji)

1. 4 jendela x 28 hari terakhir dijadikan data uji (pengujian bergulir).
2. Setelan (`min_samples_leaf`, `max_depth`) dipilih hanya dari 2 jendela validasi sebelum data uji.
3. Model diuji sekali pada jendela uji dan dibandingkan dengan moving average 28 hari.
4. Ukuran: MAE dan RMSE, serta rasio MAE (RF / baseline). Rasio di bawah 1 berarti RF lebih baik.

## Bentuk fungsi yang disepakati

```python
forecast(latih, n_hari) -> np.ndarray   # n_hari angka, tidak negatif
```

- `latih`: `pd.Series` harian, indeks tanggal berurutan tanpa celah, hari kosong = 0.
- Data kurang dari 60 hari, ada NaN, atau tanggal bolong menghasilkan `ValueError` dengan pesan jelas.
- `random_state=42`, jadi hasilnya sama jika diulang.

## Hasil awal (data dummy DS saat ini)

| Kelompok | Rata-rata rasio MAE (RF / MA28) |
|---|---|
| Tinggi (3 obat) | 1,00 |
| Sedang (4 obat) | 0,98 |
| Rendah (1 obat) | 1,26 |

Hasilnya hampir seri dengan baseline. Itu sesuai harapan karena data dummy ini tidak
memuat pola waktu yang bisa dipelajari (korelasi pemakaian antar hari hampir nol).
Jangan menyimpulkan bahwa RF atau baseline lebih baik untuk apotek sebenarnya.
Untuk obat yang jarang laku, RF lebih buruk dari baseline.

## Catatan

- Data dummy: hasil menunjukkan alur berjalan, bukan akurasi nyata.
- Dua obat sirup (satuan botol) dikeluarkan dari evaluasi default karena skalanya berbeda.
- Model dilatih ulang per obat. Latih satu obat sekitar 0,1 detik dan ramal 28 hari sekitar 0,3 detik (diukur di sandbox, laptopmu bisa berbeda).
