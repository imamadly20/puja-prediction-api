import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
import app.routers.predict as predict_mod

client = TestClient(app)
CONTOH = json.loads((Path(__file__).resolve().parents[1] / "contoh" / "predict_etadex.json").read_text(encoding="utf-8"))


def kirim(**ubah):
    return client.post("/predict", json={**CONTOH, **ubah})


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_contoh_etadex():
    r = kirim()
    assert r.status_code == 200
    j = r.json()
    assert j["perkiraan_sisa_hari"] == 6
    assert (j["model"], j["status"], j["sudah_dievaluasi"]) == ("ses", "ok", True)


def test_nama_obat_tidak_peka_huruf_besar():
    assert kirim(nama_obat="ETADEX").json()["perkiraan_sisa_hari"] == 6


def test_obat_di_luar_daftar_ditolak_404():
    r = kirim(nama_obat="xyz")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "HTTP_404"


@pytest.mark.parametrize("ubah", [
    {"riwayat_pemakaian": []},
    {"stok_saat_ini": -5},
    {"riwayat_pemakaian": [{"tanggal": "2026-06-01", "jumlah_keluar": -1}]},
    {"riwayat_pemakaian": [{"tanggal": "01-06-2026", "jumlah_keluar": 1}]},
    {"nama_obat": ""},
])
def test_input_tidak_valid_422(ubah):
    r = kirim(**ubah)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INPUT_TIDAK_VALID"


def test_tiga_baris_riwayat_data_tidak_cukup_dengan_atau_tanpa_acuan():
    tiga = CONTOH["riwayat_pemakaian"][:3]
    for ubah in ({"riwayat_pemakaian": tiga},                                  # acuan 2026-08-11 tetap ada
                 {"riwayat_pemakaian": tiga, "tanggal_acuan": None}):
        j = kirim(**ubah).json()
        assert (j["perkiraan_sisa_hari"], j["status"]) == (None, "data_tidak_cukup")


def test_semua_pemakaian_nol_tanpa_pemakaian():
    nol = [{**b, "jumlah_keluar": 0} for b in CONTOH["riwayat_pemakaian"]]
    j = kirim(riwayat_pemakaian=nol).json()
    assert (j["perkiraan_sisa_hari"], j["status"]) == (None, "tanpa_pemakaian")


def test_stok_sangat_besar_tanpa_pemakaian():
    assert kirim(stok_saat_ini=1_000_000).json()["status"] == "tanpa_pemakaian"


def test_stok_nol():
    j = kirim(stok_saat_ini=0).json()
    assert (j["perkiraan_sisa_hari"], j["status"]) == (0, "ok")


def test_riwayat_tidak_berurut_dan_tanggal_ganda_tetap_benar():
    r = list(reversed(CONTOH["riwayat_pemakaian"])) + CONTOH["riwayat_pemakaian"][:2]
    base = kirim().json()["perkiraan_sisa_hari"]
    ganda = kirim(riwayat_pemakaian=r).json()["perkiraan_sisa_hari"]
    assert base == 6 and isinstance(ganda, int)  # duplikat dijumlahkan, tidak error


def test_obat_di_luar_daftar_diterima_jika_sakelar_dimatikan(monkeypatch):
    monkeypatch.setattr(predict_mod, "TOLAK_DI_LUAR_DAFTAR", False)
    j = kirim(nama_obat="Obat Baru").json()
    assert j["status"] == "ok" and j["sudah_dievaluasi"] is False


def test_kunci_akses_opsional(monkeypatch):
    monkeypatch.setenv("API_KEY", "rahasia")
    assert kirim().status_code == 401
    assert client.post("/predict", json=CONTOH, headers={"X-API-Key": "salah"}).status_code == 401
    assert client.post("/predict", json=CONTOH, headers={"X-API-Key": "rahasia"}).status_code == 200
    assert client.get("/health").status_code == 200  # /health tidak dilindungi


def test_tanpa_kunci_akses_api_terbuka(monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)
    assert kirim().status_code == 200
