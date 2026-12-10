# Titik masuk untuk Vercel: Vercel mencari objek `app` di file ini.
# Kode API tetap di app/main.py, jadi vercel dan uji lokal tidak terpengaruh.
from app.main import app  # noqa: F401
