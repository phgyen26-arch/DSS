"""THUẬT TOÁN 3: PROPHET. Mô hình được chọn để dự báo 2026."""
import logging

import pandas as pd

from .chung import cac_thang_toi

# Prophet là thư viện riêng, nên kiểm tra xem đã cài chưa
try:
    from prophet import Prophet
    logging.getLogger("cmdstanpy").setLevel(logging.ERROR)   # ẩn dòng thông báo của Prophet
    CO_PROPHET = True
except ImportError:
    CO_PROPHET = False


def du_bao_prophet(du_lieu):
    cac_thang = cac_thang_toi(du_lieu)
    tuong_lai = pd.DataFrame({"ds": cac_thang})
    ket_qua = {}
    for chuoi in du_lieu.columns:
        # Đổi chuỗi sang dạng bảng ds, y mà Prophet yêu cầu
        bang_p = pd.DataFrame({"ds": du_lieu.index, "y": du_lieu[chuoi].values})

        mo_hinh = Prophet(growth="flat", seasonality_mode="multiplicative",
                          yearly_seasonality=3, weekly_seasonality=False,
                          daily_seasonality=False, uncertainty_samples=0)
        mo_hinh.fit(bang_p)
        ket_qua[chuoi] = mo_hinh.predict(tuong_lai)["yhat"].values
    return pd.DataFrame(ket_qua, index=cac_thang)[du_lieu.columns]
