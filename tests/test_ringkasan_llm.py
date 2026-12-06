"""Pengujian panggil_llm tanpa jaringan: klien Gemini diganti tiruan (fake)."""
from types import SimpleNamespace

import pytest

from app import ringkasan

DATA = {
    "obat": [
        {"nama": "Etadex", "sisa_stok": 100, "status": "menipis", "perkiraan_sisa_hari": 7},
        {"nama": "Betahistine", "sisa_stok": 0, "status": "habis", "perkiraan_sisa_hari": None},
    ]
}
TEKS_BENAR = "1 obat sudah habis: Betahistine. Etadex menipis dan diperkirakan habis dalam 7 hari."


class _Model:
    def __init__(self, teks=None, galat=None):
        self.teks, self.galat, self.panggilan = teks, galat, []

    def generate_content(self, **kw):
        self.panggilan.append(kw)
        if self.galat:
            raise self.galat
        return SimpleNamespace(text=self.teks)


def _pasang(monkeypatch, model):
    monkeypatch.setattr(ringkasan, "_klien", lambda: SimpleNamespace(models=model))
    monkeypatch.setenv("RINGKASAN_AI", "aktif")
    ringkasan.CACHE.clear()


def test_panggil_llm_mengembalikan_teks_tanpa_spasi_berlebih(monkeypatch):
    model = _Model(teks=f"  {TEKS_BENAR}\n")
    _pasang(monkeypatch, model)
    assert ringkasan.panggil_llm(DATA) == TEKS_BENAR


def test_panggil_llm_mengirim_prompt_dan_suhu_rendah(monkeypatch):
    model = _Model(teks=TEKS_BENAR)
    _pasang(monkeypatch, model)
    ringkasan.panggil_llm(DATA)
    kw = model.panggilan[0]
    assert "Etadex" in kw["contents"] and "Betahistine" in kw["contents"]
    assert kw["config"].temperature <= 0.3


def test_nama_model_bisa_diganti_lewat_variabel(monkeypatch):
    model = _Model(teks=TEKS_BENAR)
    _pasang(monkeypatch, model)
    monkeypatch.setenv("GEMINI_MODEL", "model-uji")
    ringkasan.panggil_llm(DATA)
    assert model.panggilan[0]["model"] == "model-uji"


def test_jawaban_kosong_menjadi_exception(monkeypatch):
    _pasang(monkeypatch, _Model(teks="   "))
    with pytest.raises(ValueError):
        ringkasan.panggil_llm(DATA)


def test_tanpa_kunci_api_menjadi_exception(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        ringkasan._klien()


def test_timeout_jatuh_ke_templat(monkeypatch):
    _pasang(monkeypatch, _Model(galat=TimeoutError("lambat")))
    hasil = ringkasan.buat_ringkasan(DATA)
    assert hasil["sumber"] == "templat"
    assert hasil["ringkasan"] == ringkasan.susun_templat(DATA)


def test_jawaban_kosong_jatuh_ke_templat(monkeypatch):
    _pasang(monkeypatch, _Model(teks=""))
    assert ringkasan.buat_ringkasan(DATA)["sumber"] == "templat"


def test_jawaban_benar_dipakai_dan_masuk_cache(monkeypatch):
    model = _Model(teks=TEKS_BENAR)
    _pasang(monkeypatch, model)
    assert ringkasan.buat_ringkasan(DATA)["sumber"] == "llm"
    assert ringkasan.buat_ringkasan(DATA)["sumber"] == "llm"
    assert len(model.panggilan) == 1  # panggilan kedua dari cache


def test_jawaban_mengarang_angka_ditolak(monkeypatch):
    _pasang(monkeypatch, _Model(teks="Etadex diperkirakan habis dalam 3 hari."))
    assert ringkasan.buat_ringkasan(DATA)["sumber"] == "templat"
