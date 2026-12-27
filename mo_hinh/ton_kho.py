"""
MÔ HÌNH TỒN KHO: tồn kho an toàn, điểm đặt hàng, lượng đặt.
Notebook bước 5 và web cùng dùng file này nên kết quả luôn giống nhau.
"""
from statistics import NormalDist

import numpy as np
import pandas as pd


def trai_theo_ngay(du_bao):
    """Đổi dự báo theo tháng thành theo ngày. Mỗi cột là một chuỗi (thuốc, khu vực)."""
    bang_thang = du_bao.pivot(index="month", columns=["medicine", "region"], values="forecast_daily")
    ngay_cuoi = bang_thang.index.max() + pd.offsets.MonthEnd(0)
    cac_ngay = pd.date_range(bang_thang.index.min(), ngay_cuoi)
    dau_thang = cac_ngay.to_period("M").to_timestamp()
    return bang_thang.loc[dau_thang].set_index(cac_ngay)


def goi_y_dat_hang(ngay, bang_ngay, sai_so, ton_kho,
                   L=7, muc_phuc_vu=0.95, so_ngay_dat=30, he_so_nhu_cau=1.0):
    """Trả về bảng gợi ý đặt hàng cho từng thuốc x khu vực."""
    ngay = pd.Timestamp(ngay)

    # Hệ số z ứng với mức phục vụ
    z = NormalDist().inv_cdf(muc_phuc_vu)

    # Độ bất định của từng chuỗi, xếp đúng thứ tự cột của bảng dự báo
    sigma = sai_so.set_index(["medicine", "region"])["sigma_ratio"].loc[bang_ngay.columns]

    # Dự báo trong lúc chờ giao hàng (L ngày) và trong kỳ bán tiếp theo
    bat_dau_ky_sau = ngay + pd.Timedelta(days=L)
    cho_hang = bang_ngay.loc[ngay: ngay + pd.Timedelta(days=L - 1)] * he_so_nhu_cau
    ky_sau = bang_ngay.loc[bat_dau_ky_sau: bat_dau_ky_sau + pd.Timedelta(days=so_ngay_dat - 1)] * he_so_nhu_cau
    if len(cho_hang) + len(ky_sau) < L + so_ngay_dat:
        raise ValueError("Ngày quyết định quá gần cuối kỳ dự báo")

    # Tồn kho an toàn, điểm đặt hàng, mức tồn mục tiêu
    kq = pd.DataFrame({
        "avg_daily": cho_hang.mean(),
        "lead_demand": cho_hang.sum(),
        "safety_stock": z * sigma * cho_hang.mean() * np.sqrt(L),
    })
    kq["reorder_point"] = kq["lead_demand"] + kq["safety_stock"]
    kq["target_level"] = kq["reorder_point"] + ky_sau.sum()

    # Ghép tồn kho hiện có
    kq = kq.rename_axis(["medicine", "region"]).reset_index()
    kq = kq.merge(ton_kho, on=["medicine", "region"], how="left", validate="one_to_one")
    kq["position"] = kq["on_hand"] + kq["in_transit"]

    # Chỉ đặt khi tồn + hàng đang về không vượt quá điểm đặt hàng
    can_dat = kq["position"] <= kq["reorder_point"]
    kq["order_qty"] = np.where(can_dat, np.ceil(kq["target_level"] - kq["position"]), 0)
    kq["days_left"] = (kq["on_hand"] / kq["avg_daily"]).round(1)

    # Mức ưu tiên và cảnh báo cận hạn
    kq["priority"] = np.select(
        [can_dat & (kq["position"] < kq["lead_demand"]), can_dat],
        ["1-Khẩn cấp", "2-Cần đặt"], default="3-Đủ hàng")
    kq["near_expiry"] = np.where(kq["expiry_days"] <= 90, "Cận hạn", "")

    # Làm tròn số
    cot = ["lead_demand", "safety_stock", "reorder_point", "target_level", "order_qty"]
    kq[cot] = kq[cot].round().astype(int)
    kq["avg_daily"] = kq["avg_daily"].round(1)
    return kq.sort_values(["priority", "days_left"]).reset_index(drop=True)


def tom_tat(kq):
    """Các con số tổng hợp dùng cho thẻ chỉ số và phần what-if."""
    return {
        "Khẩn cấp": int((kq["priority"] == "1-Khẩn cấp").sum()),
        "Tổng chuỗi cần đặt": int((kq["order_qty"] > 0).sum()),
        "Tổng lượng đặt": int(kq["order_qty"].sum()),
        "Tổng tồn kho an toàn": int(kq["safety_stock"].sum()),
    }
