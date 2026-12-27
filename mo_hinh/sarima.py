"""THUẬT TOÁN 2: SARIMA. Tham số mặc định được chọn bằng AIC ở notebook bước 4."""
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX


def du_bao_sarima(du_lieu, order=(0, 0, 0), seasonal_order=(0, 1, 1, 12)):
    ket_qua = {}
    for chuoi in du_lieu.columns:
        mo_hinh = SARIMAX(du_lieu[chuoi], order=order, seasonal_order=seasonal_order)
        ket_qua[chuoi] = mo_hinh.fit(disp=False).forecast(12)
    return pd.DataFrame(ket_qua)[du_lieu.columns]
