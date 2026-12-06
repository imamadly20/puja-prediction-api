from datetime import date, timedelta

from app.forecast import hitung_sisa_hari, seri_mingguan


def harian(mulai, n, jumlah=1.0):
    return [(mulai + timedelta(days=i), jumlah) for i in range(n)]


def test_seri_mingguan_blok_7_hari_dari_acuan():
    r = harian(date(2026, 1, 1), 14)  # 14 hari berturut-turut, masing-masing 1
    assert seri_mingguan(r) == [7.0, 7.0]


def test_minggu_terakhir_tidak_parsial_dan_hari_kosong_dihitung_nol():
    r = [(date(2026, 1, 1), 5), (date(2026, 1, 14), 3)]
    # acuan 14 Jan: minggu 1 = 8-14 Jan (3), minggu sebelumnya = 1-7 Jan (5)
    assert seri_mingguan(r) == [5.0, 3.0]


def test_catatan_setelah_acuan_diabaikan():
    r = [(date(2026, 1, 1), 5), (date(2026, 1, 20), 99)]
    assert seri_mingguan(r, acuan=date(2026, 1, 7)) == [5.0]


def test_data_kurang_dari_min_minggu():
    r = harian(date(2026, 1, 1), 28, 2.0)  # 4 minggu
    h = hitung_sisa_hari(100, r, model="ma4")
    assert (h.sisa_hari, h.status) == (None, "data_tidak_cukup")


def test_pemakaian_konstan_menghasilkan_sisa_hari_yang_benar():
    r = harian(date(2026, 1, 1), 70, 7.0)  # 10 minggu, 7 per hari
    h = hitung_sisa_hari(70, r, model="ma4")
    assert (h.sisa_hari, h.status, h.model) == (10, "ok", "ma4")


def test_stok_nol_menghasilkan_nol_hari():
    r = harian(date(2026, 1, 1), 70, 7.0)
    assert hitung_sisa_hari(0, r, model="ma4").sisa_hari == 0


def test_catatan_jarang_di_rentang_panjang_dianggap_data_kurang():
    # 3 catatan saja, tetapi acuan 10 minggu kemudian: dulu menghasilkan angka puluhan ribu hari
    r = [(date(2026, 1, 1), 3), (date(2026, 1, 2), 2), (date(2026, 1, 3), 1)]
    h = hitung_sisa_hari(100, r, model="ses", acuan=date(2026, 3, 15))
    assert (h.sisa_hari, h.status) == (None, "data_tidak_cukup")


def test_semua_nol_selama_cukup_lama_adalah_tanpa_pemakaian():
    r = harian(date(2026, 1, 1), 70, 0.0)
    h = hitung_sisa_hari(100, r, model="ma4")
    assert (h.sisa_hari, h.status) == (None, "tanpa_pemakaian")


def test_hasil_di_atas_batas_hari_menjadi_tanpa_pemakaian():
    r = harian(date(2026, 1, 1), 70, 7.0)  # 7 per hari
    assert hitung_sisa_hari(7 * 365, r, model="ma4").status == "ok"            # tepat 365 hari
    assert hitung_sisa_hari(7 * 366, r, model="ma4").status == "tanpa_pemakaian"  # 366 hari
