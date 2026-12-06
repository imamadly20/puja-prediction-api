# Catatan perubahan

## 0.3.0 (kerangka ringkasan AI)

- **Endpoint baru `POST /ringkasan`** (`app/routers/ringkasan.py`, skema di `app/schemas.py`), dilindungi kunci akses yang sama dengan `/predict`.
- **`app/ringkasan.py`:** templat tanpa AI, pemeriksa angka (menolak angka yang tidak cocok dengan data), `bangun_prompt`, perakit `buat_ringkasan`
  (sakelar `RINGKASAN_AI`, cache, cadangan templat), dan `panggil_llm` yang **belum diisi** (tugas Gen AI).
- `.env.example`: `RINGKASAN_AI=nonaktif`. Versi aplikasi di `main.py` dinaikkan ke 0.3.0 (versi 0.2.0 pada perbaikan sebelumnya belum sempat dinaikkan).
- 29 uji baru (`tests/test_ringkasan.py`), total 59.

## 0.2.0 (perbaikan hasil review)

### Diperbaiki

1. **Sisa hari tidak masuk akal pada data yang jarang** (`app/forecast.py`).
   Sebelumnya kecukupan data hanya dinilai dari rentang minggu antara catatan pertama dan `tanggal_acuan`.
   Tiga catatan pemakaian dengan `tanggal_acuan` 2026-08-11 menghasilkan `perkiraan_sisa_hari: 32254` dengan status `ok`
   (skenario 4 di README hanya benar jika `tanggal_acuan` tidak diisi).
   Sekarang:
   - pemakaian > 0 yang hanya tercatat di kurang dari 4 minggu → `data_tidak_cukup`;
   - hasil di atas 365 hari → `tanpa_pemakaian` (stok tidak habis dalam waktu dekat).
   Pada 10 obat dummy x 5 nilai stok, 16 dari 50 kasus berubah, semuanya kasus yang sebelumnya bernilai 430 sampai 121.842 hari.
2. **`.gitignore` tidak sesuai README.** README menyebut data asli (`*.xlsx`) dan `data_bersih.csv` / `seri_mingguan.csv`
   tidak dilacak, tetapi `.gitignore` tidak memuatnya. Sekarang `*.xlsx` diabaikan, kecuali `notebooks/Data dummy stok obat.xlsx`.
   Berkas yang sudah terlanjur dilacak perlu dilepas dengan `git rm --cached <berkas>`.
3. **Peringatan pandas** di `ml/regresi/model_regresi.py`: `dayofweek` diganti `day_of_week`.

### Ditambahkan

4. **Pengujian otomatis API** (`tests/test_api.py`, `tests/test_forecast.py`, `pytest.ini`): 26 uji baru.
   Total 30 uji bersama 4 uji `ml/regresi`. `requirements-dev.txt` kini memuat pytest, httpx, httpx2, dan scikit-learn.
5. **Kunci akses opsional** (`app/keamanan.py`): jika `API_KEY` diisi, `/predict` wajib memakai header `X-API-Key`
   (salah atau hilang → 401). Kosong = API terbuka seperti sebelumnya. `/health` tidak dilindungi.
6. **Penanda `sudah_dievaluasi`** pada jawaban `/predict` (field baru bernilai true/false) dan sakelar
   `tolak_obat_di_luar_daftar` (bawaan `true`, perilaku lama: obat di luar daftar ditolak 404).

### Perubahan kontrak untuk Full Stack
- Jawaban 200 punya satu field baru, `sudah_dievaluasi`. Field lama tidak berubah.
- `tanpa_pemakaian` kini juga berarti "pemakaian sangat rendah, stok tidak habis dalam 365 hari".
- `data_tidak_cukup` kini juga berlaku jika pemakaian tercatat di kurang dari 4 minggu.
- Respons 401 baru, hanya jika `API_KEY` diisi.

### Tidak diubah
Model SES yang terpilih, notebook, `model_config.json`, data dummy, dan hasil perbandingan model.
