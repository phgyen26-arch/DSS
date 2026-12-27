"""
BƯỚC 6 - DASHBOARD HỆ HỖ TRỢ RA QUYẾT ĐỊNH ĐẶT HÀNG THUỐC
Cách chạy:  py -3.11 -m streamlit run app.py
Cần có cùng thư mục: tinh_toan.py và các file CSV của bước 2, 4, 5
"""
import os
from datetime import date

import pandas as pd
import streamlit as st

from tinh_toan import goi_y_dat_hang, tom_tat, trai_theo_ngay

# ---------------------------------------------------------------
# 1. CÀI ĐẶT TRANG
# ---------------------------------------------------------------
st.set_page_config(page_title="DSS đặt hàng thuốc", page_icon="💊", layout="wide")
st.title("💊 Hệ hỗ trợ ra quyết định đặt hàng thuốc")
st.caption("Dự báo nhu cầu và gợi ý đặt hàng cho 10 thuốc tại 8 khu vực, năm 2026")

# ---------------------------------------------------------------
# 2. KIỂM TRA VÀ ĐỌC DỮ LIỆU
# ---------------------------------------------------------------
FILE_CAN_CO = {
    "du_lieu_sach_theo_thang.csv": "bước 2",
    "du_bao_2026.csv": "bước 4",
    "sai_so_du_bao.csv": "bước 4",
    "goi_y_dat_hang.csv": "bước 5",
}
thieu = [f"{ten} ({buoc})" for ten, buoc in FILE_CAN_CO.items() if not os.path.exists(ten)]
if thieu:
    st.error("Thiếu file: " + ", ".join(thieu) + ". Hãy chạy notebook của bước đó trước.")
    st.stop()


# st.cache_data giúp chỉ đọc file một lần, các lần bấm sau sẽ nhanh hơn.
# Tham số thoi_diem là giờ sửa file: file đổi thì dữ liệu được đọc lại.
@st.cache_data
def doc_du_lieu(thoi_diem):
    lich_su = pd.read_csv("du_lieu_sach_theo_thang.csv", parse_dates=["month"])
    du_bao = pd.read_csv("du_bao_2026.csv", parse_dates=["month"])
    sai_so = pd.read_csv("sai_so_du_bao.csv")

    # Tồn kho ngày 31/12/2025, bước 5 đã lấy từ cột stock_level của file gốc
    ton = pd.read_csv("goi_y_dat_hang.csv")
    ton = ton[["medicine", "region", "on_hand", "in_transit", "expiry_days"]]
    ton = ton.sort_values(["medicine", "region"]).reset_index(drop=True)
    return lich_su, du_bao, sai_so, ton


lich_su, du_bao, sai_so, ton_goc = doc_du_lieu(tuple(os.path.getmtime(f) for f in FILE_CAN_CO))
bang_ngay = trai_theo_ngay(du_bao)
ds_thuoc = sorted(du_bao["medicine"].unique())
ds_khu_vuc = sorted(du_bao["region"].unique())

# ---------------------------------------------------------------
# 3. THANH BÊN: NGƯỜI DÙNG CHỌN THAM SỐ
# ---------------------------------------------------------------
st.sidebar.header("Tham số quyết định")
ngay_qd = st.sidebar.date_input("Ngày quyết định", value=date(2026, 1, 1),
                                min_value=date(2026, 1, 1), max_value=date(2026, 10, 1))
L = st.sidebar.slider("Thời gian giao hàng (ngày)", 1, 30, 7)
phuc_vu = st.sidebar.slider("Mức phục vụ (%)", 80, 99, 95)
so_ngay_dat = st.sidebar.slider("Mỗi lần đặt đủ bán (ngày)", 7, 60, 30)

st.sidebar.header("Bộ lọc")
chon_thuoc = st.sidebar.multiselect("Thuốc (để trống = tất cả)", ds_thuoc)
chon_kv = st.sidebar.multiselect("Khu vực (để trống = tất cả)", ds_khu_vuc)


def loc(bang):
    """Giữ lại các thuốc và khu vực người dùng đã chọn."""
    if chon_thuoc:
        bang = bang[bang["medicine"].isin(chon_thuoc)]
    if chon_kv:
        bang = bang[bang["region"].isin(chon_kv)]
    return bang


# Tên cột tiếng Việt để hiển thị
TEN_COT = {
    "priority": "Ưu tiên", "medicine": "Thuốc", "region": "Khu vực",
    "on_hand": "Tồn hiện có", "in_transit": "Đang về", "days_left": "Đủ bán (ngày)",
    "safety_stock": "Tồn an toàn", "reorder_point": "Điểm đặt hàng",
    "order_qty": "Lượng gợi ý", "expiry_days": "Hạn còn (ngày)", "near_expiry": "Cảnh báo hạn",
}

# ---------------------------------------------------------------
# 4. CÁC TAB
# ---------------------------------------------------------------
tab_dat, tab_ton, tab_db, tab_wi, tab_mh = st.tabs(
    ["📦 Gợi ý đặt hàng", "🏬 Tồn kho", "📈 Dự báo", "🔀 What-if", "🧪 Mô hình và giả định"])

# --- Tab Tồn kho: chạy trước vì các tab khác cần số tồn kho ---
with tab_ton:
    st.subheader("Tồn kho hiện có")
    st.write("Số ban đầu lấy từ file gốc, ngày 31/12/2025. Bấm vào ô **Tồn hiện có** hoặc "
             "**Đang về** để sửa, gợi ý đặt hàng sẽ tính lại ngay.")
    ton_sua = st.data_editor(ton_goc.rename(columns=TEN_COT), hide_index=True,
                             disabled=["Thuốc", "Khu vực", "Hạn còn (ngày)"], key="bang_ton")

# Đổi tên cột về như cũ; ô bị xóa trống hoặc số âm thì coi là 0
ton_kho = ton_sua.rename(columns={v: k for k, v in TEN_COT.items()})
ton_kho[["on_hand", "in_transit"]] = ton_kho[["on_hand", "in_transit"]].fillna(0).clip(lower=0)

# Tính gợi ý với tham số người dùng chọn
kq = goi_y_dat_hang(ngay_qd, bang_ngay, sai_so, ton_kho, L, phuc_vu / 100, so_ngay_dat)

# --- Tab Gợi ý đặt hàng ---
with tab_dat:
    if ngay_qd != date(2026, 1, 1):
        st.warning("Tồn kho đang là số ngày 31/12/2025. Hãy cập nhật ở tab Tồn kho cho đúng ngày quyết định.")

    kq_loc = loc(kq)
    so = tom_tat(kq_loc)
    o1, o2, o3, o4 = st.columns(4)
    o1.metric("Khẩn cấp", so["Khẩn cấp"])
    o2.metric("Cần đặt (gồm khẩn cấp)", f"{so['Tổng chuỗi cần đặt']} / {len(kq_loc)}")
    o3.metric("Tổng lượng gợi ý đặt", f"{so['Tổng lượng đặt']:,}")
    o4.metric("Lô cận hạn (≤ 90 ngày)", int((kq_loc["near_expiry"] != "").sum()))

    st.subheader("Danh sách cần đặt")
    can_dat = kq_loc[kq_loc["order_qty"] > 0].reset_index(drop=True)
    if can_dat.empty:
        st.success("Chưa có thuốc nào cần đặt với tham số hiện tại.")
    else:
        st.write("Người quản lý quyết định cuối cùng: sửa cột **Lượng duyệt** nếu cần, rồi tải phiếu về.")
        cot = ["priority", "medicine", "region", "on_hand", "in_transit", "days_left",
               "reorder_point", "expiry_days", "near_expiry", "order_qty"]
        phieu = can_dat[cot].rename(columns=TEN_COT)
        phieu["Lượng duyệt"] = phieu["Lượng gợi ý"]

        # Chỉ cho sửa cột Lượng duyệt
        khoa = [c for c in phieu.columns if c != "Lượng duyệt"]
        phieu_duyet = st.data_editor(phieu, hide_index=True, disabled=khoa)
        st.caption("Nếu đổi tham số hoặc bộ lọc, cột Lượng duyệt sẽ trở về bằng Lượng gợi ý.")
        st.download_button("⬇️ Tải phiếu đặt hàng (CSV)",
                           phieu_duyet.to_csv(index=False).encode("utf-8-sig"),
                           file_name=f"phieu_dat_hang_{ngay_qd}.csv", mime="text/csv")

    with st.expander("Xem tất cả thuốc và khu vực"):
        cot_day_du = ["priority", "medicine", "region", "on_hand", "in_transit", "days_left",
                      "safety_stock", "reorder_point", "order_qty", "expiry_days", "near_expiry"]
        st.dataframe(kq_loc[cot_day_du].rename(columns=TEN_COT), hide_index=True)

# --- Tab Dự báo ---
with tab_db:
    st.subheader("Lịch sử bán và dự báo 2026")
    c1, c2 = st.columns(2)
    thuoc = c1.selectbox("Thuốc", ["Tất cả"] + ds_thuoc)
    kv = c2.selectbox("Khu vực", ["Tất cả"] + ds_khu_vuc)

    # Lọc theo lựa chọn; "Tất cả" thì giữ nguyên
    ls, db = lich_su[lich_su["month"] >= "2022-01-01"], du_bao
    if thuoc != "Tất cả":
        ls, db = ls[ls["medicine"] == thuoc], db[db["medicine"] == thuoc]
    if kv != "Tất cả":
        ls, db = ls[ls["region"] == kv], db[db["region"] == kv]

    # Cộng theo tháng và đặt cạnh nhau thành 2 đường
    bieu_do = pd.DataFrame({
        "Thực tế": ls.groupby("month")["units_sold"].sum(),
        "Dự báo 2026": db.groupby("month")["forecast_units"].sum(),
    })
    st.line_chart(bieu_do)

    tong_26 = bieu_do["Dự báo 2026"].dropna()
    tong_25 = bieu_do.loc["2025-01-01":"2025-12-01", "Thực tế"].sum()
    o1, o2, o3 = st.columns(3)
    o1.metric("Tổng dự báo 2026", f"{tong_26.sum():,.0f}", f"{(tong_26.sum() / tong_25 - 1) * 100:+.1f}% so với 2025")
    o2.metric("Tháng cao nhất", f"Tháng {tong_26.idxmax().month}", f"{tong_26.max():,.0f} đơn vị", delta_color="off")
    o3.metric("Tháng thấp nhất", f"Tháng {tong_26.idxmin().month}", f"{tong_26.min():,.0f} đơn vị", delta_color="off")

# --- Tab What-if ---
with tab_wi:
    st.subheader("Nếu tình huống thay đổi thì sao?")
    st.write("Cơ sở là tham số ở thanh bên. Kéo các thanh dưới đây để tạo kịch bản của bạn.")
    c1, c2, c3 = st.columns(3)
    tang = c1.slider("Nhu cầu thay đổi (%)", -50, 100, 60, step=5)
    L_moi = c2.slider("Thời gian giao hàng mới (ngày)", 1, 30, 7)
    pv_moi = c3.slider("Mức phục vụ mới (%)", 80, 99, 95)

    # Mỗi kịch bản: (thời gian giao, mức phục vụ, hệ số nhu cầu)
    kich_ban = {
        "1. Cơ sở": (L, phuc_vu, 1.0),
        "2. Kịch bản của bạn": (L_moi, pv_moi, 1 + tang / 100),
        "3. Có dịch (+60%)": (L, phuc_vu, 1.6),
        "4. Giao chậm gấp đôi (tối đa 30 ngày)": (min(L * 2, 30), phuc_vu, 1.0),
        "5. Mức phục vụ 99%": (L, 99, 1.0),
    }
    dong = {}
    for ten, (l_kb, pv_kb, hs_kb) in kich_ban.items():
        k = goi_y_dat_hang(ngay_qd, bang_ngay, sai_so, ton_kho, l_kb, pv_kb / 100, so_ngay_dat, hs_kb)
        dong[ten] = tom_tat(loc(k))
    bang_wi = pd.DataFrame(dong).T

    st.dataframe(bang_wi)
    st.write("**Tổng lượng đặt theo kịch bản**")
    st.bar_chart(bang_wi["Tổng lượng đặt"])

# --- Tab Mô hình và giả định ---
with tab_mh:
    st.subheader("Mô hình dự báo")
    st.write(f"Mô hình đang dùng: **{du_bao['model'].iloc[0]}**")
    if os.path.exists("so_sanh_mo_hinh.csv"):
        st.dataframe(pd.read_csv("so_sanh_mo_hinh.csv").round(2), hide_index=True)
        st.caption("WAPE: tổng sai số tuyệt đối chia cho tổng lượng bán, càng thấp càng tốt. "
                   "Baseline chỉ là mốc so sánh; mô hình được chọn trong 3 thuật toán còn lại.")
    else:
        st.info("Chưa có file so_sanh_mo_hinh.csv. Hãy xuất bảng so sánh từ notebook bước 4.")

    st.subheader("Công thức")
    st.markdown("""
- **Tồn kho an toàn** = z × σ × √L
- **Điểm đặt hàng** = nhu cầu dự báo trong L ngày chờ giao + tồn kho an toàn
- **Lượng đặt** = điểm đặt hàng + nhu cầu kỳ tiếp theo − tồn hiện có − hàng đang về
- Chỉ đặt khi tồn hiện có + hàng đang về không vượt quá điểm đặt hàng
""")

    st.subheader("Giả định và hạn chế")
    st.markdown("""
- Lượng bán, tồn kho và hạn dùng lấy từ file dữ liệu của nhóm. Bộ dữ liệu có đặc điểm của dữ liệu mô phỏng.
- Thời gian giao hàng, mức phục vụ và số ngày mỗi lần đặt là giả định, người dùng thay đổi được.
- Chưa tính chi phí đặt hàng và lưu kho.
- Hàng đang về được coi là về kịp; cần kiểm tra ngày giao thật.
""")
