"""Hàm dùng chung cho các mô hình dự báo."""
import pandas as pd


# Hàm tạo danh sách các tháng cần dự báo, bắt đầu ngay sau tháng cuối của tập huấn luyện
def cac_thang_toi(du_lieu, so_thang=12):
    bat_dau = du_lieu.index[-1] + pd.DateOffset(months=1)
    return pd.date_range(bat_dau, periods=so_thang, freq="MS")
