import pytest

from app import ringkasan


@pytest.fixture(autouse=True)
def _tanpa_kunci_dan_cache(monkeypatch):
    """Pengujian tidak boleh memanggil Gemini sungguhan dan tidak boleh terpengaruh cache."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    ringkasan.CACHE.clear()