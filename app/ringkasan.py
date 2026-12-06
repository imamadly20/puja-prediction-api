"""Ringkasan kondisi stok: templat tanpa AI, pemeriksa angka, prompt, dan perakit dengan cadangan.

Prinsip: angka dan keputusan datang dari backend dan model prediksi. Model bahasa HANYA menyusun
kalimat dari data yang dikirim. Setiap kegagalan (AI nonaktif, error, lambat, atau berisi angka
karangan) berakhir pada ringkasan templat, sehingga dashboard selalu punya ringkasan.

Yang perlu diisi: fungsi `panggil_llm` (bagian paling bawah dari tugas Gen AI).
"""
import hashlib
import json
import os
import re
from typing import Callable, Optional

SATUAN = r"(?:tab|tablet|kaplet|kapsul|botol|ampul|vial|strip)"
CACHE: dict[str, str] = {}   # hanya hasil AI yang lolos pemeriksaan
CACHE_MAKS = 128


def ai_aktif() -> bool:
    """Sakelar: AI hanya dipakai jika RINGKASAN_AI=aktif (bawaan nonaktif)."""
    return os.getenv("RINGKASAN_AI", "nonaktif").strip().lower() == "aktif"


# ------------------------------------------------------------------ templat (cadangan)
def susun_templat(data: dict) -> str:
    """Ringkasan tanpa AI, disusun langsung dari data."""
    obat = data["obat"]
    habis = [o["nama"] for o in obat if o["status"] == "habis"]
    menipis = [o["nama"] for o in obat if o["status"] == "menipis"]
    kalimat = []
    if habis:
        kalimat.append(f"{len(habis)} obat sudah habis: {', '.join(habis)}.")
    if menipis:
        kalimat.append(f"{len(menipis)} obat menipis: {', '.join(menipis)}.")
    ada_hari = [o for o in obat if o.get("perkiraan_sisa_hari")]
    if ada_hari:
        o = min(ada_hari, key=lambda x: x["perkiraan_sisa_hari"])
        kalimat.append(f"{o['nama']} diperkirakan habis dalam {o['perkiraan_sisa_hari']} hari.")
    if not kalimat:
        kalimat.append("Semua obat dalam kondisi aman.")
    return " ".join(kalimat)


# ------------------------------------------------------------------ pemeriksa angka
def angka_valid(teks: str, data: dict) -> bool:
    """True jika setiap angka di teks cocok dengan data menurut konteksnya.

    - "N hari": N harus perkiraan_sisa_hari obat yang disebut di kalimat itu
    - "N obat": N harus jumlah obat per status (atau total)
    - "N tablet/kapsul/...": N harus sisa_stok salah satu obat
    - angka yang merupakan bagian nama obat (misalnya "Ometilson 4 mg") diperbolehkan
    Angka lain (tanggal, persen, dan seterusnya) dianggap tidak valid.
    Catatan: yang diperiksa hanya angka, bukan makna kata (misalnya status).
    """
    obat = data["obat"]
    jumlah = {len(obat)} | {sum(1 for o in obat if o["status"] == s) for s in ("habis", "menipis", "aman")}
    stok = {o["sisa_stok"] for o in obat}
    for kalimat in re.split(r"(?<=[.!?])\s+", teks):
        disebut = [o for o in obat if o["nama"].lower() in kalimat.lower()]
        hari_ok = {o["perkiraan_sisa_hari"] for o in disebut if o.get("perkiraan_sisa_hari")}
        for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*([A-Za-z]+)?", kalimat):
            angka = float(m.group(1).replace(",", "."))
            kata = (m.group(2) or "").lower()
            if kata == "hari":
                if angka not in hari_ok:
                    return False
            elif kata == "obat":
                if angka not in jumlah:
                    return False
            elif re.fullmatch(SATUAN, kata):
                if angka not in stok:
                    return False
            elif not any(m.group(1) in o["nama"] for o in disebut):
                return False
    return True


# ------------------------------------------------------------------ prompt
def bangun_prompt(data: dict) -> str:
    """Instruksi untuk model bahasa. Aturannya sengaja selaras dengan `angka_valid`."""
    return (
        "Kamu menulis ringkasan kondisi stok obat untuk pegawai apotek.\n"
        "Aturan:\n"
        "1. Tulis maksimal 3 kalimat dalam bahasa Indonesia yang sederhana.\n"
        "2. Gunakan hanya obat dan angka pada data di bawah. Jangan menambah obat, angka, "
        "tanggal, persentase, atau perkiraan lain.\n"
        '3. Sebut angka hari hanya dalam bentuk "N hari" untuk obat yang punya perkiraan_sisa_hari. '
        'Sebut jumlah obat hanya dalam bentuk "N obat".\n'
        "4. Jangan memberi saran medis atau saran pembelian.\n"
        "5. Jika semua obat berstatus aman, katakan bahwa semua obat aman.\n\n"
        "Data (JSON):\n"
        + json.dumps(data, ensure_ascii=False)
        + "\n\nRingkasan:"
    )


# ------------------------------------------------------------------ panggilan model bahasa
def panggil_llm(data: dict) -> str:
    """TODO (tugas Gen AI): panggil API model bahasa dan kembalikan teks ringkasan.

    Petunjuk:
    - Susun masukan dengan `bangun_prompt(data)`.
    - Ikuti dokumentasi resmi penyedia (kini Google AI Studio / Gemini). Nama model dan paket
      klien cepat berubah, jadi jangan menyalin dari contoh lama. Catat paketnya di requirements.txt.
    - Ambil kunci dari variabel lingkungan (GEMINI_API_KEY), jangan ditulis di kode.
    - Pasang batas waktu sekitar 10 detik dan suhu rendah supaya jawaban stabil.
    - Kembalikan teks saja. Jika terjadi error atau timeout, biarkan exception naik:
      `buat_ringkasan` otomatis jatuh ke templat.
    """
    raise NotImplementedError("panggil_llm belum diisi")


# ------------------------------------------------------------------ perakit
def _kunci(data: dict) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def buat_ringkasan(data: dict, llm: Optional[Callable[[dict], str]] = None) -> dict:
    """Coba AI (jika sakelar aktif), periksa hasilnya, dan jatuh ke templat bila ada masalah."""
    llm = llm or panggil_llm
    if ai_aktif():
        kunci = _kunci(data)
        if kunci in CACHE:
            return {"ringkasan": CACHE[kunci], "sumber": "llm"}
        try:
            teks = (llm(data) or "").strip()
            if teks and angka_valid(teks, data):
                if len(CACHE) >= CACHE_MAKS:
                    CACHE.pop(next(iter(CACHE)))
                CACHE[kunci] = teks
                return {"ringkasan": teks, "sumber": "llm"}
        except Exception:
            pass  # error, timeout, kuota habis, dan seterusnya: pakai templat
    return {"ringkasan": susun_templat(data), "sumber": "templat"}
