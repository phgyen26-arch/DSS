"""THUẬT TOÁN 1: HOLT-WINTERS (mùa vụ nhân, chu kỳ 12 tháng, không xu hướng)."""
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing


def du_bao_holt_winters(du_lieu):
    ket_qua = {}
    # Lặp qua từng chuỗi, mỗi chuỗi huấn luyện một mô hình riêng
    for chuoi in du_lieu.columns:
        mo_hinh = ExponentialSmoothing(du_lieu[chuoi], trend=None, seasonal="mul",
                                       seasonal_periods=12, initialization_method="estimated")
        ket_qua[chuoi] = mo_hinh.fit().forecast(12)
    return pd.DataFrame(ket_qua)[du_lieu.columns]
