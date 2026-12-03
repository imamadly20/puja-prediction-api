from preprocessing import muat_data, siapkan_seri
from model_regresi import forecast

df = muat_data("Data dummy stok obat.xlsx")
s = siapkan_seri(df, "Etadex")
print(forecast(s, 28))      # ramalan pemakaian 28 hari ke depan

from metrik import hari_sampai_habis
pred = forecast(s, 28)
print(hari_sampai_habis(pred, 100))   # sisa stok 100 -> 8

import pandas as pd
tanggal = pd.date_range(s.index[-1] + pd.Timedelta(days=1), periods=28)
tabel = pd.DataFrame({"tanggal": tanggal, "ramalan": pred.round(1)})
tabel["kumulatif"] = tabel["ramalan"].cumsum().round(1)
print(tabel)