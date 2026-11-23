# API Prediksi Stok Apotek Puja

Menjalankan lokal:

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python -m uvicorn app.main:app --reload

Endpoint: `GET /health`, `POST /predict` (dokumentasi di `/docs`).
Status saat ini: respons contoh, belum memakai model asli.