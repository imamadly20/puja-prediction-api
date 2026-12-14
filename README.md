# API Prediksi Stok Apotek Puja

Layanan FastAPI yang memperkirakan **berapa hari lagi stok obat habis**, berdasarkan stok saat ini dan riwayat pemakaian harian. Bagian dari capstone Asah 2026 (A26-CS168), dikerjakan oleh jalur Gen AI.

- Hosting: Vercel (fungsi serverless, region Singapura)
- Alamat API: https://puja-prediction-api.vercel.app
- Dokumentasi interaktif: https://puja-prediction-api.vercel.app/docs (Swagger UI)
- Status: model dilatih/dievaluasi pada **data dummy resmi**; belum ada data asli

---

## Isi

1. [Latar belakang dan permasalahan](#latar-belakang-dan-permasalahan)
2. [Struktur proyek](#struktur-proyek)
3. [Menjalankan secara lokal](#menjalankan-secara-lokal)
4. [Kontrak API](#kontrak-api)
5. [Cara kerja prediksi](#cara-kerja-prediksi)
6. [Perbandingan model](#perbandingan-model)
7. [Pengujian](#pengujian)
8. [Deploy ke Vercel](#deploy-ke-vercel)
9. [Keterbatasan dan langkah berikutnya](#keterbatasan-dan-langkah-berikutnya)

---

## Latar belakang dan permasalahan

### Masalah yang ingin diselesaikan

Apotek harus menjaga stok obat cukup untuk melayani pembeli, tetapi tidak menumpuk stok berlebih. Dua risikonya berlawanan:

- **Kehabisan stok**: pembeli tidak terlayani dan penjualan hilang.
- **Kelebihan stok**: modal tertahan dan obat berisiko kedaluwarsa sebelum terjual.

Keputusan kapan harus memesan ulang bergantung pada satu pertanyaan: **"dengan stok sekarang, berapa hari lagi obat ini habis?"** Angka stok saja tidak menjawabnya, karena kecepatan pemakaian tiap obat berbeda dan berubah dari minggu ke minggu. Stok 100 tablet bisa cukup untuk sebulan pada obat yang jarang keluar, tetapi hanya beberapa hari pada obat yang sering keluar. Tanpa perkiraan, pemesanan ulang bergantung pada perkiraan manual dan mudah terlambat atau berlebihan.

### Yang dikerjakan model

Model memperkirakan **sisa hari sampai stok habis** untuk setiap obat, dari dua masukan:

| Masukan | Keluaran |
|---|---|
| stok saat ini dan riwayat pemakaian harian | `perkiraan_sisa_hari` (bilangan bulat, atau `null` bila data belum cukup) dan `status` hasil prediksi |

Hasilnya dipakai dashboard untuk menampilkan kondisi tiap obat (`aman`, `menipis`, `habis`, yang ditentukan backend dari angka ini) dan menjadi bahan ringkasan di bagian atas dashboard.

### Cara masalah dirumuskan

Ini adalah masalah **peramalan deret waktu**:

1. Pemakaian harian dijumlahkan per minggu menjadi deret mingguan.
2. Model meramal pemakaian **minggu depan**.
3. Sisa hari dihitung dari `stok saat ini / (ramalan mingguan / 7)`, dibulatkan ke bawah.

Pemakaian per minggu dipilih, bukan per hari, karena pemakaian harian obat di apotek berfluktuasi tajam dan banyak hari bernilai nol, sehingga deret mingguan lebih stabil untuk diramal. Rincian langkahnya ada di bagian [Cara kerja prediksi](#cara-kerja-prediksi).

### Pengguna dan penggunaan

API ini dipanggil oleh backend dan dashboard yang dibangun tim Full Stack. Pengguna akhirnya staf apotek yang membaca dashboard untuk memutuskan obat mana yang perlu segera dipesan ulang.

### Ukuran keberhasilan

Model dinilai terhadap **baseline** sederhana (`ma4`, rata-rata pemakaian 4 minggu terakhir) dengan metrik yang sama:

- **MAE, RMSE, dan MASE** pada evaluasi rolling-origin mingguan (notebook).
- **Galat total 28 hari**, yang paling dekat dengan keluaran "stok habis dalam berapa hari" (`ml/regresi`).

Model dianggap layak dipakai bila tidak lebih buruk dari baseline dan menghasilkan sisa hari yang masuk akal. Hasil perbandingan dan alasan memilih `ses` ada di bagian [Perbandingan model](#perbandingan-model).

### Peran model bahasa (AI)

Selain prediksi, API menyediakan `POST /ringkasan` yang mengubah angka stok dan sisa hari menjadi beberapa kalimat untuk dashboard. **AI hanya menyusun kalimat dari angka yang sudah dihitung backend dan model prediksi; AI tidak memprediksi apa pun.** Angka dalam kalimat diperiksa terhadap data, dan bila ada yang tidak cocok atau AI gagal, hasilnya diganti templat tanpa AI.

### Cakupan dan batasan

Model dievaluasi pada data dummy dan belum pada data asli apotek. Prediksi memakai laju pemakaian rata-rata, tanpa memodelkan musim atau stok masuk di masa depan. Daftar lengkapnya ada di bagian [Keterbatasan dan langkah berikutnya](#keterbatasan-dan-langkah-berikutnya).

---

## Struktur proyek

```
puja-prediction-api/
├── app/
│   ├── main.py              # aplikasi FastAPI: CORS, format error seragam, /health
│   ├── schemas.py           # skema request/response (Pydantic)
│   ├── forecast.py          # logika prediksi: seri mingguan, model, sisa hari
│   ├── model_config.json    # model terpilih + daftar obat yang dimodelkan (keluaran notebook)
│   ├── keamanan.py          # kunci akses opsional (header X-API-Key) untuk /predict
│   ├── ringkasan.py         # ringkasan stok: templat, pemeriksa angka, prompt, perakit, panggil_llm
│   └── routers/
│       ├── predict.py       # endpoint POST /predict
│       └── ringkasan.py     # endpoint POST /ringkasan
├── notebooks/
│   ├── model_prediksi_stok.ipynb   # pembersihan data, evaluasi model, penulisan model_config.json
│   └── Data dummy stok obat.xlsx   # data dummy resmi (10 sheet)
├── ml/regresi/              # model Random Forest dari tim regresi + skrip perbandingan
│   ├── baseline.py  evaluasi.py  metrik.py  model_regresi.py  preprocessing.py
│   ├── bandingkan_model.py          # membandingkan semua model dengan satu protokol
│   ├── hasil_perbandingan.csv       # keluaran bandingkan_model.py
│   └── tests/                       # pytest untuk model_regresi.py
├── contoh/
│   └── predict_etadex.json  # contoh body request untuk /predict
├── tests/                   # pytest untuk API dan logika prediksi (test_api.py, test_forecast.py)
├── CHANGELOG.md             # catatan perubahan dan alasannya
├── pytest.ini
├── index.py                 # titik masuk untuk Vercel (mengimpor app dari app/main.py)
├── vercel.json              # region dan file yang dikecualikan dari bundle
├── requirements.txt         # dependensi untuk menjalankan API
├── requirements-dev.txt     # tambahan untuk notebook dan evaluasi
└── README.md
```

File hasil notebook (`notebooks/data_bersih.csv`, `notebooks/seri_mingguan.csv`) dan data asli (`*.xlsx`) tidak dilacak Git (lihat `.gitignore`).

---

## Menjalankan secara lokal

Prasyarat: Python 3.13 dan Git.

```powershell
git clone <url-repo>
cd puja-prediction-api

python -m venv .venv
.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Buka:

- http://127.0.0.1:8000/health: cek server hidup
- http://127.0.0.1:8000/docs: coba endpoint langsung dari browser

Catatan Windows: bila antivirus memblokir `pip.exe` atau `uvicorn.exe`, selalu panggil lewat `python -m pip` dan `python -m uvicorn`. Jika `requirements.txt` dibuat dengan `>` di PowerShell, file-nya berkode UTF-16 dan akan gagal dibaca. Simpan ulang sebagai UTF-8.

Untuk notebook dan perbandingan model:

```powershell
python -m pip install -r requirements-dev.txt
```

### Variabel lingkungan

| Variabel | Fungsi | Contoh |
|---|---|---|
| `ALLOWED_ORIGINS` | Daftar asal (CORS) yang boleh memanggil API, dipisah koma | `http://localhost:3000,https://situs-fullstack.example` |
| `PORT` | Port server untuk menjalankan lokal (tidak dipakai di Vercel) | `8000` |
| `GEMINI_MODEL` | Nama model Gemini untuk `/ringkasan`. Bawaan `gemini-3.5-flash-lite` (atau nilai `MODEL_BAWAAN` di `app/ringkasan.py`) | `gemini-3.5-flash-lite` |
| `API_KEY` | Opsional. Jika diisi, `/predict` dan `/ringkasan` wajib menyertakan header `X-API-Key` yang sama. Kosong = API terbuka. `/health` tidak dilindungi | `rahasia-panjang` |
| `RINGKASAN_AI` | `aktif` memakai model bahasa untuk `/ringkasan`; selain itu (bawaan `nonaktif`) selalu templat tanpa AI. Aktifkan hanya untuk demo dengan data dummy | `nonaktif` |
| `GEMINI_API_KEY` | Kunci API model bahasa, hanya dibaca jika `RINGKASAN_AI=aktif`. Jangan di-commit | (rahasia) |

Jangan commit file `.env`.

---

## Kontrak API

### `GET /health`

Mengecek server hidup. Mengembalikan status ok.

### `POST /predict`

**Request**

```json
{
  "nama_obat": "Etadex",
  "stok_saat_ini": 100,
  "riwayat_pemakaian": [
    {"tanggal": "2026-06-14", "jumlah_keluar": 4},
    {"tanggal": "2026-06-15", "jumlah_keluar": 3}
  ],
  "tanggal_acuan": "2026-08-11"
}
```

| Field | Tipe | Wajib | Aturan |
|---|---|---|---|
| `nama_obat` | string | ya | minimal 1 karakter; tidak peka huruf besar/kecil; harus ada di daftar `obat` pada `model_config.json` |
| `stok_saat_ini` | integer | ya | ≥ 0 |
| `riwayat_pemakaian` | array | ya | minimal 1 elemen |
| `riwayat_pemakaian[].tanggal` | date `YYYY-MM-DD` | ya | |
| `riwayat_pemakaian[].jumlah_keluar` | integer | ya | ≥ 0 |
| `tanggal_acuan` | date | tidak | tanggal "hari ini" untuk menghitung minggu terakhir; bawaan: tanggal terakhir di riwayat. Catatan pemakaian setelah tanggal ini diabaikan |

Contoh lengkap (51 baris riwayat): `contoh/predict_etadex.json`.

**Response 200**

```json
{
  "nama_obat": "Etadex",
  "perkiraan_sisa_hari": 6,
  "model": "ses",
  "status": "ok",
  "sudah_dievaluasi": true
}
```

| `status` | Arti | `perkiraan_sisa_hari` | `model` |
|---|---|---|---|
| `ok` | prediksi berhasil | bilangan bulat ≥ 0 | model yang dipakai |
| `data_tidak_cukup` | riwayat kurang dari 8 minggu, atau pemakaian tercatat hanya di kurang dari 4 minggu | `null` | `tidak_ada` |
| `tanpa_pemakaian` | pemakaian nol atau sangat rendah: stok diperkirakan tidak habis dalam 365 hari | `null` | model yang dipakai |

**Penting untuk antarmuka (Full Stack):** `perkiraan_sisa_hari` bisa `null`. Tampilkan pesan sesuai `status`, misalnya "data belum cukup" atau "tidak ada pemakaian".

`sudah_dievaluasi` bernilai `true` jika obat termasuk daftar yang dipakai saat evaluasi model (`obat` di `model_config.json`), dan `false` jika belum pernah diuji (hanya muncul jika `tolak_obat_di_luar_daftar` diubah menjadi `false`, lihat bagian Cara kerja). Antarmuka boleh memberi catatan "belum diuji" untuk nilai `false`.

### Format error (seragam)

```json
{"error": {"code": "HTTP_404", "message": "Obat 'xyz' belum tersedia untuk prediksi."}}
```

| Kondisi | HTTP | `error.code` |
|---|---|---|
| Obat tidak ada di daftar model | 404 | `HTTP_404` |
| Body tidak valid (field hilang, riwayat kosong, nilai negatif, dsb.) | 422 | `INPUT_TIDAK_VALID` (dengan `detail`) |
| Kunci akses salah atau hilang (hanya jika `API_KEY` diisi) | 401 | `HTTP_401` |

### `POST /ringkasan` (ringkasan kondisi stok)

Menyusun beberapa kalimat untuk kartu di atas dashboard. **Angka dan status berasal dari backend dan model prediksi; AI hanya menyusun kalimat.**

Request (backend mengirim hasil perhitungan, bukan riwayat transaksi):

```json
{
  "obat": [
    {"nama": "Etadex", "sisa_stok": 100, "status": "menipis", "perkiraan_sisa_hari": 7},
    {"nama": "Betahistine", "sisa_stok": 0, "status": "habis", "perkiraan_sisa_hari": null}
  ]
}
```

`status` harus `aman`, `menipis`, atau `habis` (ditentukan backend). `perkiraan_sisa_hari` boleh `null`. Minimal 1 obat, maksimal 200.

Response 200:

```json
{
  "ringkasan": "1 obat sudah habis: Betahistine. 1 obat menipis: Etadex. Etadex diperkirakan habis dalam 7 hari.",
  "sumber": "templat",
  "dibuat_pada": "2026-12-06T03:00:00Z"
}
```

`sumber` bernilai `llm` (disusun model bahasa dan lolos pemeriksaan angka) atau `templat` (tanpa AI). Antarmuka sebaiknya menampilkan penandanya. Error: 422 `INPUT_TIDAK_VALID`, dan 401 jika `API_KEY` diisi.

Aturan: AI hanya aktif jika `RINGKASAN_AI=aktif`. Setiap kegagalan (error, timeout, kuota habis, jawaban kosong, atau angka yang tidak cocok dengan data) otomatis menghasilkan templat, jadi endpoint selalu menjawab 200. Hasil AI yang lolos disimpan sementara (cache) menurut isi data. Model yang dipakai: `gemini-3.5-flash-lite` (bisa diganti lewat `GEMINI_MODEL`). Batas waktu panggilan 10 detik; jika habis, hasilnya templat.

---

## Cara kerja prediksi

1. **Seri mingguan.** Pemakaian harian dijumlahkan per blok 7 hari, dihitung mundur dari `tanggal_acuan`, sehingga minggu terakhir tidak pernah parsial. Hari tanpa catatan dihitung 0.
2. **Cek kecukupan data.** Kurang dari 8 minggu, atau pemakaian > 0 hanya tercatat di kurang dari 4 minggu → `data_tidak_cukup`. (Pemakaian nol sama sekali selama 8 minggu atau lebih adalah `tanpa_pemakaian`, bukan data kurang.)
3. **Ramalan minggu depan.** Memakai model yang tertulis di `app/model_config.json` (saat ini `ses`).
4. **Sisa hari.** `stok_saat_ini / (ramalan_mingguan / 7)`, dibulatkan ke bawah. Hasil di atas 365 hari tidak dianggap bermakna dan dikembalikan sebagai `tanpa_pemakaian`.

Batas-batas ini (`min_minggu`, `min_minggu_berpemakaian`, `batas_hari`) punya nilai bawaan di `app/forecast.py` dan bisa ditimpa lewat `model_config.json`. Perhatian: notebook menulis ulang file itu, jadi kunci tambahan akan hilang jika notebook dijalankan lagi.

Model yang tersedia di `app/forecast.py`:

| Nama | Penjelasan |
|---|---|
| `naive` | pemakaian minggu terakhir |
| `ma4` | rata-rata 4 minggu terakhir (**baseline**, juga cadangan bila `ses` gagal) |
| `ma8` | rata-rata 8 minggu terakhir |
| `ses` | exponential smoothing sederhana, statsmodels (**model terpilih**) |
| `ets_damped` | exponential smoothing tren teredam (statsmodels) |

Bila statsmodels tidak terpasang atau pelatihan gagal, otomatis dipakai `ma4`. Nilai `model` pada respons selalu menunjukkan model yang benar-benar dipakai.

**Mengganti model:** ubah nilai `"model"` di `app/model_config.json` (misalnya `"ma4"`), lalu jalankan ulang server. Tidak perlu mengubah kode.

**Menambah obat:** tambahkan namanya ke daftar `"obat"` di file yang sama. Daftar kosong berarti semua nama obat diterima.

**Obat di luar daftar:** bawaannya ditolak 404 (obat belum pernah dievaluasi). Daftar itu hanya penjaga pintu dan tidak dipakai untuk melatih apa pun; model dihitung ulang dari riwayat yang dikirim pada tiap permintaan. Untuk menerima semua obat, tambahkan `"tolak_obat_di_luar_daftar": false` di `model_config.json` (atau kosongkan daftar). Jawaban lalu memuat `sudah_dievaluasi: false` untuk obat di luar daftar.

---

## Perbandingan model

Syarat capstone: minimal dua model dengan metrik yang sama, lengkap dengan baseline. Ada dua evaluasi yang saling melengkapi.

### A. Evaluasi mingguan (notebook)

`notebooks/model_prediksi_stok.ipynb` mengevaluasi `ma4`, `ma8`, `ses`, dan `ets_damped` dengan **rolling-origin** (8 minggu uji), metrik **MAE, RMSE, dan MASE**. Hasilnya: **selisih antar model kecil dan tidak ada yang jelas mengalahkan baseline**. Angka lengkap ada di notebook dan pada bagian `metrik` di `app/model_config.json`. Pemilihan akhir mempertimbangkan juga evaluasi B di bawah.

### B. Evaluasi satu protokol dengan Random Forest (`ml/regresi`)

Tim regresi memakai deret **harian** dan 4 jendela uji × 28 hari. Semua model dibandingkan dengan protokol yang sama oleh `ml/regresi/bandingkan_model.py`:

```powershell
cd ml\regresi
python bandingkan_model.py "..\..\notebooks\Data dummy stok obat.xlsx"
```

Data: 8 obat tablet dari data dummy resmi. Rasio adalah metrik model dibagi metrik `ma28` per obat, lalu dirata-rata (< 1 berarti lebih baik dari baseline). `ma28` setara `ma4` mingguan. **Galat total 28 hari** = |jumlah ramalan 28 hari − jumlah aktual|, yang paling dekat dengan keluaran "stok habis dalam berapa hari".

| Model | rasio MAE | rasio RMSE | rasio galat total 28 hari | galat total 28 hari (rata-rata) |
|---|---|---|---|---|
| naive7 | 0,932 | 1,015 | 2,315 | 99,7 |
| **ma28 (baseline)** | 1,000 | 1,000 | 1,000 | 70,6 |
| ma56 | 1,012 | 0,985 | 1,080 | 54,1 |
| ses | 1,034 | 0,966 | **0,797** | **45,3** |
| ets_damped | 1,044 | 0,978 | 0,871 | 49,0 |
| rf (Random Forest) | 1,024 | 1,013 | 1,010 | 54,2 |

Jumlah obat (dari 8) dengan metrik terendah:

| Metrik | naive7 | ma28 | ma56 | ses | ets_damped | rf |
|---|---|---|---|---|---|---|
| MAE | 2 | 2 | 0 | 1 | 0 | 3 |
| RMSE | 2 | 1 | 0 | 4 | 1 | 0 |
| Galat total 28 hari | 1 | 1 | 1 | 3 | 2 | 0 |

Tabel lengkap per obat: `ml/regresi/hasil_perbandingan.csv`. ses dan ets_damped dipastikan tidak jatuh ke baseline secara diam-diam (tidak ada obat yang hasilnya identik dengan `ma28`).

### Kesimpulan

- Menurut MAE semua model berada dalam ±4% dari baseline. **Random Forest tidak mengalahkan baseline.**
- `ses` paling baik pada galat total 28 hari (lebih baik dari baseline pada 7 dari 8 obat, median rasio 0,64), tetapi sedikit lebih buruk pada MAE.
- **Model terpilih: `ses`**, disepakati tim. Alasannya galat total 28 hari paling rendah, metrik yang paling dekat dengan keluaran API (stok habis dalam berapa hari). Kekurangannya: MAE sedikit lebih buruk dari baseline (rasio 1,034).
- Data dummy tidak memiliki pola waktu, sehingga selisih antar model kecil dan belum bisa dianggap kesimpulan. Pilihan ini **harus dievaluasi ulang** saat data asli tersedia. `ma4` tetap menjadi baseline dan cadangan otomatis bila `ses` gagal dilatih.

---

## Pengujian

```powershell
python -m pytest
```

Menjalankan 70 uji otomatis: `tests/test_api.py` (endpoint, validasi, kunci akses, sakelar daftar obat), `tests/test_forecast.py` (seri mingguan, aturan data kurang, batas hasil), `tests/test_ringkasan.py` (templat, pemeriksa angka, sakelar, cadangan, cache, endpoint), dan `ml/regresi/tests/` (model Random Forest).

Skenario pengujian endpoint yang juga dicatat di worksheet pengujian (semuanya sudah ada di `tests/test_api.py`):

| No | Skenario | Hasil yang diharapkan |
|---|---|---|
| 1 | Etadex, 51 baris riwayat, `tanggal_acuan` 2026-08-11 | 200, `perkiraan_sisa_hari: 6`, `model: ses`, `status: ok` |
| 2 | `nama_obat: "xyz"` | 404, `HTTP_404` |
| 3 | `riwayat_pemakaian: []` | 422, `INPUT_TIDAK_VALID` |
| 4 | Etadex, 3 baris riwayat | 200, `perkiraan_sisa_hari: null`, `status: data_tidak_cukup` |

---

## Deploy ke Vercel

Repo GitHub diimpor sebagai project di Vercel (Add New → Project). Vercel mendeteksi FastAPI dari `requirements.txt` dan `index.py`, jadi Build Command dan Output Directory dikosongkan.

| Pengaturan | Nilai |
|---|---|
| Framework Preset | FastAPI (atau Other) |
| Titik masuk | `index.py` (mengimpor `app` dari `app/main.py`) |
| Region | `sin1` (diatur di `vercel.json`) |
| Environment | `ALLOWED_ORIGINS` = alamat situs Full Stack; `API_KEY` (opsional) = kunci rahasia untuk header `X-API-Key`; `RINGKASAN_AI` = `aktif` atau `nonaktif`; `GEMINI_API_KEY` = kunci Gemini (rahasia, hanya diisi di Vercel); `GEMINI_MODEL` = `gemini-3.5-flash-lite` |

Setiap push ke `main` membangun ulang otomatis. Uji `/health` lalu `/predict` dengan `contoh/predict_etadex.json` di alamat online. Hasilnya harus sama dengan uji lokal.

---

## Keterbatasan dan langkah berikutnya

- Evaluasi memakai data dummy tanpa pola waktu. Hasil perbandingan model **harus diulang** setelah data asli tersedia: jalankan ulang notebook (isi `DATA_ASLI`) dan `bandingkan_model.py`.
- Bawaannya hanya obat pada daftar `obat` di `model_config.json` yang bisa diprediksi (bisa diubah, lihat Cara kerja).
- Riwayat minimal 8 minggu dengan pemakaian di sedikitnya 4 minggu; kurang dari itu → `data_tidak_cukup`.
- Hasil di atas 365 hari dikembalikan sebagai `tanpa_pemakaian`.
- Prediksi memakai laju pemakaian rata-rata. Lonjakan musiman atau stok masuk di masa depan tidak dimodelkan.
- Vercel berjalan serverless: tidak ada penyimpanan lokal yang awet dan cache `/ringkasan` di memori bisa hilang saat instance berganti. Respons pertama setelah lama sepi bisa lebih lambat.
