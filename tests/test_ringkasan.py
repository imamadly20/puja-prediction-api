import logging
import pytest
from fastapi.testclient import TestClient

import app.ringkasan as r
from app.main import app

client = TestClient(app)

DATA = {"obat": [
    {"nama": "Etadex", "sisa_stok": 100, "status": "menipis", "perkiraan_sisa_hari": 7},
    {"nama": "Betahistine", "sisa_stok": 0, "status": "habis", "perkiraan_sisa_hari": None},
    {"nama": "Carbidu", "sisa_stok": 490, "status": "aman", "perkiraan_sisa_hari": None},
    {"nama": "Ometilson 4 mg", "sisa_stok": 560, "status": "aman", "perkiraan_sisa_hari": None},
]}


@pytest.fixture(autouse=True)
def bersih(monkeypatch):
    r.CACHE.clear()
    monkeypatch.delenv("RINGKASAN_AI", raising=False)
    monkeypatch.delenv("API_KEY", raising=False)


# ---- templat
def test_templat_memuat_status_dan_hari_terdekat():
    t = r.susun_templat(DATA)
    assert "1 obat sudah habis: Betahistine." in t
    assert "1 obat menipis: Etadex." in t
    assert "Etadex diperkirakan habis dalam 7 hari." in t


def test_templat_semua_aman():
    aman = {"obat": [{"nama": "A", "sisa_stok": 50, "status": "aman", "perkiraan_sisa_hari": None}]}
    assert r.susun_templat(aman) == "Semua obat dalam kondisi aman."


# ---- pemeriksa angka
@pytest.mark.parametrize("teks", [
    "Etadex menipis dan diperkirakan habis dalam 7 hari. 1 obat sudah habis, yaitu Betahistine.",
    "Sisa Etadex 100 tablet, diperkirakan habis dalam 7 hari. Ometilson 4 mg aman.",
    "Semua obat aman.",
])
def test_angka_valid_diterima(teks):
    assert r.angka_valid(teks, DATA)


@pytest.mark.parametrize("teks", [
    "Etadex diperkirakan habis dalam 3 hari.",             # angka hari salah
    "Betahistine diperkirakan habis dalam 7 hari.",        # hari tertukar obat
    "5 obat menipis.",                                     # jumlah salah
    "Etadex habis pada 12 Desember.",                      # tanggal karangan
    "Etadex turun 20% minggu ini.",                        # persen karangan
    "Sisa Etadex 999 tablet.",                             # stok salah
])
def test_angka_valid_menolak(teks):
    assert not r.angka_valid(teks, DATA)


def test_prompt_memuat_data_dan_aturan_kunci():
    p = r.bangun_prompt(DATA)
    assert "Etadex" in p and "Jangan memberi saran medis" in p and "maksimal 3 kalimat" in p


# ---- perakit: sakelar, cadangan, cache
BAIK = lambda d: "Etadex menipis dan diperkirakan habis dalam 7 hari. Betahistine sudah habis."


def test_sakelar_nonaktif_tidak_memanggil_ai(monkeypatch):
    panggilan = []
    hasil = r.buat_ringkasan(DATA, llm=lambda d: panggilan.append(1) or BAIK(d))
    assert hasil["sumber"] == "templat" and panggilan == []


def test_ai_aktif_dan_lolos_pemeriksaan(monkeypatch):
    monkeypatch.setenv("RINGKASAN_AI", "aktif")
    assert r.buat_ringkasan(DATA, llm=BAIK) == {"ringkasan": BAIK(DATA), "sumber": "llm"}


def test_ai_mengarang_angka_jatuh_ke_templat(monkeypatch):
    monkeypatch.setenv("RINGKASAN_AI", "aktif")
    h = r.buat_ringkasan(DATA, llm=lambda d: "Etadex diperkirakan habis dalam 3 hari.")
    assert h["sumber"] == "templat" and "7 hari" in h["ringkasan"]


@pytest.mark.parametrize("galat", [TimeoutError("lambat"), RuntimeError("kuota habis"), NotImplementedError()])
def test_ai_error_jatuh_ke_templat(monkeypatch, galat):
    monkeypatch.setenv("RINGKASAN_AI", "aktif")
    def rusak(d): raise galat
    assert r.buat_ringkasan(DATA, llm=rusak)["sumber"] == "templat"


def test_ai_menjawab_kosong_jatuh_ke_templat(monkeypatch):
    monkeypatch.setenv("RINGKASAN_AI", "aktif")
    assert r.buat_ringkasan(DATA, llm=lambda d: "  ")["sumber"] == "templat"


def test_cache_tidak_memanggil_ai_dua_kali_untuk_data_sama(monkeypatch):
    monkeypatch.setenv("RINGKASAN_AI", "aktif")
    n = []
    def hitung(d): n.append(1); return BAIK(d)
    r.buat_ringkasan(DATA, llm=hitung); r.buat_ringkasan(DATA, llm=hitung)
    assert len(n) == 1
    ubah = {"obat": [{**DATA["obat"][0], "perkiraan_sisa_hari": 6}] + DATA["obat"][1:]}
    r.buat_ringkasan(ubah, llm=lambda d: "Semua obat aman.")  # data berbeda = kunci cache berbeda
    assert len(r.CACHE) <= 2


def test_templat_tidak_disimpan_di_cache():
    r.buat_ringkasan(DATA)
    assert r.CACHE == {}


# ---- endpoint
def test_endpoint_bawaan_memakai_templat():
    res = client.post("/ringkasan", json=DATA)
    assert res.status_code == 200
    j = res.json()
    assert j["sumber"] == "templat" and "Etadex" in j["ringkasan"] and j["dibuat_pada"]


def test_endpoint_dengan_ai(monkeypatch):
    monkeypatch.setenv("RINGKASAN_AI", "aktif")
    monkeypatch.setattr(r, "panggil_llm", BAIK)
    assert client.post("/ringkasan", json=DATA).json()["sumber"] == "llm"


def test_endpoint_ai_belum_diisi_tetap_menjawab_templat(monkeypatch):
    monkeypatch.setenv("RINGKASAN_AI", "aktif")   # panggil_llm masih NotImplementedError
    j = client.post("/ringkasan", json=DATA).json()
    assert j["sumber"] == "templat"


@pytest.mark.parametrize("body", [
    {"obat": []},
    {"obat": [{"nama": "A", "sisa_stok": 5, "status": "kritis", "perkiraan_sisa_hari": None}]},
    {"obat": [{"nama": "A", "sisa_stok": -1, "status": "aman"}]},
    {},
])
def test_endpoint_input_tidak_valid(body):
    res = client.post("/ringkasan", json=body)
    assert res.status_code == 422 and res.json()["error"]["code"] == "INPUT_TIDAK_VALID"


def test_endpoint_memakai_kunci_akses(monkeypatch):
    monkeypatch.setenv("API_KEY", "rahasia")
    assert client.post("/ringkasan", json=DATA).status_code == 401
    assert client.post("/ringkasan", json=DATA, headers={"X-API-Key": "rahasia"}).status_code == 200

# ---- log kegagalan
def test_kegagalan_ai_dicatat_tanpa_membocorkan_data(monkeypatch, caplog):
    monkeypatch.setenv("RINGKASAN_AI", "aktif")
    def rusak(d): raise TimeoutError("rahasia-xyz")
    with caplog.at_level(logging.WARNING, logger="app.ringkasan"):
        r.buat_ringkasan(DATA, llm=rusak)
    log = " ".join(rec.getMessage() for rec in caplog.records)
    assert "TimeoutError" in log
    assert "rahasia-xyz" not in log and "Etadex" not in log


def test_penolakan_pemeriksa_dicatat(monkeypatch, caplog):
    monkeypatch.setenv("RINGKASAN_AI", "aktif")
    with caplog.at_level(logging.WARNING, logger="app.ringkasan"):
        r.buat_ringkasan(DATA, llm=lambda d: "Etadex diperkirakan habis dalam 3 hari.")
    assert any("ditolak" in rec.getMessage() for rec in caplog.records)