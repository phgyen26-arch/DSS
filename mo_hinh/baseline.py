"""BASELINE: phương pháp chỉ số mùa vụ. Chỉ dùng làm mốc so sánh."""
import numpy as np
import pandas as pd

from .chung import cac_thang_toi


def du_bao_baseline(du_lieu):
    # Mức bán trung bình của từng chuỗi
    muc = du_lieu.mean()

    # Trung bình của cả 80 chuỗi trong từng tháng
    chung = du_lieu.mean(axis=1)

    # Chỉ số mùa vụ của tháng 1 đến 12
    chi_so = chung.groupby(chung.index.month).mean() / chung.mean()

    # Dự báo = mức của chuỗi x chỉ số mùa vụ của tháng
    cac_thang = cac_thang_toi(du_lieu)
    ket_qua = np.outer(chi_so.loc[cac_thang.month], muc)
    return pd.DataFrame(ket_qua, index=cac_thang, columns=du_lieu.columns)
