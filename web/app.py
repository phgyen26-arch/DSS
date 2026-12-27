"""
BƯỚC 6 - WEB APP HỖ TRỢ RA QUYẾT ĐỊNH ĐẶT HÀNG CHO NHÀ THUỐC
Cách chạy (từ thư mục gốc):  py -3.11 web/app.py
Sau đó mở trình duyệt ở http://127.0.0.1:5000
"""
import csv
import io
import sys
import threading
import webbrowser
from datetime import date
from pathlib import Path

import pandas as pd
from flask import Flask, Response, jsonify, render_template, request

# Thư mục gốc của dự án: lùi ra một cấp từ thư mục web
GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

from mo_hinh.ton_kho import goi_y_dat_hang, tom_tat, trai_theo_ngay  # noqa: E402
from web.co_so_du_lieu import KhoDuLieu  # noqa: E402

DATA_SACH = GOC / "data" / "2_da_xu_ly"
KET_QUA = GOC / "data" / "3_ket_qua"
FILE_CAN_CO = {
    DATA_SACH / "du_lieu_sach_theo_thang.csv": "bước 2",
    KET_QUA / "du_bao_2026.csv": "bước 4",
    KET_QUA / "sai_so_du_bao.csv": "bước 4",
    KET_QUA / "goi_y_dat_hang.csv": "bước 5",
}

app = Flask(__name__)
app.json.ensure_ascii = False
kho = KhoDuLieu(GOC / "data" / "4_ung_dung" / "dss.db")
bo_nho = {}      # giữ dữ liệu đã đọc để không phải đọc lại file mỗi lần bấm


class LoiNhap(Exception):
    """Người dùng nhập sai; nội dung lỗi được hiện trên màn hình."""


@app.errorhandler(LoiNhap)
def bao_loi_nhap(loi):
    return jsonify(loi=str(loi)), 400


# ---------------------------------------------------------------
# ĐỌC DỮ LIỆU
# ---------------------------------------------------------------
def file_thieu():
    return [f"{f.name} ({buoc})" for f, buoc in FILE_CAN_CO.items() if not f.exists()]


def du_lieu():
    """Đọc các file kết quả của notebook; file thay đổi thì tự đọc lại."""
    dau_vet = tuple(f.stat().st_mtime for f in FILE_CAN_CO)
    if bo_nho.get("dau_vet") != dau_vet:
        lich_su, du_bao, sai_so, goi_y = [pd.read_csv(f) for f in FILE_CAN_CO]
        lich_su["month"] = pd.to_datetime(lich_su["month"])
        du_bao["month"] = pd.to_datetime(du_bao["month"])
        ton = goi_y[["medicine", "region", "on_hand", "expiry_days"]]
        bo_nho.update(dau_vet=dau_vet, lich_su=lich_su, du_bao=du_bao, sai_so=sai_so,
                      bang_ngay=trai_theo_ngay(du_bao), ton_file=[tuple(d) for d in ton.astype(object).values.tolist()])
        kho.nap_ton_ban_dau(bo_nho["ton_file"])
    return bo_nho


def so_nguyen(gia_tri, ten, nho, lon):
    """Kiểm tra số người dùng nhập có nằm trong khoảng cho phép không."""
    try:
        so = int(gia_tri)
    except (TypeError, ValueError):
        raise LoiNhap(f"{ten} phải là số nguyên") from None
    if not nho <= so <= lon:
        raise LoiNhap(f"{ten} phải từ {nho} đến {lon:,}".replace(",", "."))
    return so


def tham_so(nguon):
    """Lấy tham số từ yêu cầu; phần nào không gửi thì dùng cài đặt đã lưu."""
    cd = kho.doc_cai_dat()
    ngay = str(nguon.get("ngay", cd["ngay"]))
    try:
        hop_le = date(2026, 1, 1) <= date.fromisoformat(ngay) <= date(2026, 10, 1)
    except ValueError:
        hop_le = False
    if not hop_le:
        raise LoiNhap("Ngày quyết định phải từ 01/01/2026 đến 01/10/2026")
    return {
        "ngay": ngay,
        "L": so_nguyen(nguon.get("L", cd["L"]), "Thời gian giao hàng", 1, 30),
        "phuc_vu": so_nguyen(nguon.get("phuc_vu", cd["phuc_vu"]), "Mức phục vụ", 80, 99),
        "so_ngay_dat": so_nguyen(nguon.get("so_ngay_dat", cd["so_ngay_dat"]), "Số ngày mỗi lần đặt", 7, 60),
    }


def tinh(ts, he_so=1.0):
    """Gọi mô hình tồn kho với tồn kho hiện tại trong cơ sở dữ liệu."""
    dl = du_lieu()
    ton = pd.DataFrame(kho.doc_ton())
    return goi_y_dat_hang(ts["ngay"], dl["bang_ngay"], dl["sai_so"], ton,
                          ts["L"], ts["phuc_vu"] / 100, ts["so_ngay_dat"], he_so)


# ---------------------------------------------------------------
# TRANG CHÍNH
# ---------------------------------------------------------------
@app.get("/")
def trang_chinh():
    return render_template("index.html", thieu=file_thieu())


@app.get("/api/khoi_tao")
def khoi_tao():
    dl = du_lieu()
    f = KET_QUA / "so_sanh_mo_hinh.csv"
    so_sanh = pd.read_csv(f).round(2).values.tolist() if f.exists() else []
    return jsonify(cai_dat=kho.doc_cai_dat(), mo_hinh=dl["du_bao"]["model"].iloc[0], so_sanh=so_sanh,
                   thuoc=sorted(dl["du_bao"]["medicine"].unique()), khu_vuc=sorted(dl["du_bao"]["region"].unique()))


# ---------------------------------------------------------------
# GỢI Ý ĐẶT HÀNG, GIẢI THÍCH, DỰ BÁO
# ---------------------------------------------------------------
@app.get("/api/de_xuat")
def de_xuat():
    he_so = 1 + so_nguyen(request.args.get("tang", 0), "Mức thay đổi nhu cầu", -50, 100) / 100
    kq = tinh(tham_so(request.args), he_so)
    return jsonify(dong=kq.to_dict("records"), tong=tom_tat(kq))


@app.get("/api/chi_tiet")
def chi_tiet():
    """Giải thích một gợi ý và chiếu tồn kho 45 ngày tới."""
    ts = tham_so({})
    kq = tinh(ts)
    chon = kq[(kq["medicine"] == request.args.get("medicine")) & (kq["region"] == request.args.get("region"))]
    if chon.empty:
        raise LoiNhap("Không tìm thấy mặt hàng này")
    d = chon.iloc[0].to_dict()

    # Nhu cầu dự báo từng ngày; hàng đang về và hàng đặt mới được coi là về sau L ngày
    bang = du_lieu()["bang_ngay"][(d["medicine"], d["region"])]
    nhu_cau = bang.loc[ts["ngay"]:].iloc[:45]
    khong_dat = co_dat = float(d["on_hand"])
    duong = []
    for i, (ngay, can) in enumerate(nhu_cau.items()):
        if i == ts["L"]:
            khong_dat += d["in_transit"]
            co_dat += d["in_transit"] + d["order_qty"]
        khong_dat, co_dat = max(khong_dat - can, 0), max(co_dat - can, 0)
        duong.append({"ngay": ngay.strftime("%Y-%m-%d"), "khong_dat": round(khong_dat), "co_dat": round(co_dat)})
    return jsonify(d=d, ts=ts, duong=duong)


@app.get("/api/du_bao")
def du_bao():
    dl = du_lieu()
    ls, db = dl["lich_su"], dl["du_bao"]
    ls = ls[ls["month"] >= "2022-01-01"]
    for cot in ("medicine", "region"):
        gia_tri = request.args.get(cot)
        if gia_tri:
            ls, db = ls[ls[cot] == gia_tri], db[db[cot] == gia_tri]
    doi = lambda s: [{"thang": k.strftime("%Y-%m"), "so": int(v)} for k, v in s.items()]  # noqa: E731
    return jsonify(thuc_te=doi(ls.groupby("month")["units_sold"].sum()),
                   du_bao=doi(db.groupby("month")["forecast_units"].sum()))


# ---------------------------------------------------------------
# TỒN KHO, CÀI ĐẶT, NHẬT KÝ
# ---------------------------------------------------------------
@app.post("/api/ton")
def sua_ton():
    g = request.get_json()
    ok = kho.sua_ton(g.get("medicine"), g.get("region"),
                     so_nguyen(g.get("on_hand"), "Tồn hiện có", 0, 1_000_000),
                     so_nguyen(g.get("expiry_days"), "Hạn dùng còn lại", 0, 5000))
    if not ok:
        raise LoiNhap("Không tìm thấy mặt hàng này")
    return jsonify(ok=True)


@app.post("/api/cai_dat")
def luu_cai_dat():
    ts = tham_so(request.get_json())
    kho.luu_cai_dat(ts)
    return jsonify(ts)


@app.post("/api/dat_lai")
def dat_lai():
    request.get_json()
    kho.nap_ton_ban_dau(du_lieu()["ton_file"], xoa_cu=True)
    return jsonify(ok=True)


@app.get("/api/nhat_ky")
def nhat_ky():
    return jsonify(kho.doc_nhat_ky())


# ---------------------------------------------------------------
# ĐƠN ĐẶT HÀNG
# ---------------------------------------------------------------
@app.get("/api/don")
def ds_don():
    return jsonify(kho.doc_don())


@app.post("/api/don")
def tao_don():
    g = request.get_json()
    ts = tham_so({})
    goi_y = tinh(ts).set_index(["medicine", "region"])["order_qty"].to_dict()
    cac_dong = {}
    for d in g.get("dong", []):
        khoa = (d.get("medicine"), d.get("region"))
        if khoa not in goi_y:
            raise LoiNhap("Đơn có mặt hàng không tồn tại")
        cac_dong[khoa] = (*khoa, int(goi_y[khoa]), so_nguyen(d.get("duyet"), f"Lượng duyệt của {khoa[0]}", 1, 1_000_000))
    if not cac_dong:
        raise LoiNhap("Hãy chọn ít nhất một mặt hàng")
    ma = kho.tao_don(ts["ngay"], str(g.get("ghi_chu", ""))[:300], list(cac_dong.values()))
    return jsonify(id=ma)


@app.post("/api/don/<int:ma>/<viec>")
def xu_ly_don(ma, viec):
    request.get_json()
    trang_thai = {"nhan": "Đã nhận", "huy": "Đã hủy"}.get(viec)
    if trang_thai is None or not kho.ket_thuc_don(ma, trang_thai):
        raise LoiNhap("Đơn này đã được xử lý trước đó hoặc không tồn tại")
    return jsonify(ok=True)


@app.get("/api/don/<int:ma>.csv")
def tai_don(ma):
    don = next((d for d in kho.doc_don() if d["id"] == ma), None)
    if don is None:
        raise LoiNhap("Không tìm thấy đơn")
    tep = io.StringIO()
    ghi = csv.writer(tep)
    ghi.writerow(["Đơn số", "Ngày quyết định", "Trạng thái", "Thuốc", "Khu vực", "Lượng gợi ý", "Lượng duyệt"])
    for d in don["dong"]:
        ghi.writerow([ma, don["ngay"], don["trang_thai"], d["medicine"], d["region"], d["goi_y"], d["duyet"]])
    return Response(tep.getvalue().encode("utf-8-sig"), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=don_dat_hang_{ma}.csv"})


if __name__ == "__main__":
    # Tự mở trình duyệt sau 1 giây; thêm --khong-mo để tắt
    if "--khong-mo" not in sys.argv:
        threading.Timer(1, webbrowser.open, ["http://127.0.0.1:5000"]).start()
    print("Web đang chạy ở http://127.0.0.1:5000 (bấm Ctrl + C để dừng)")
    app.run(host="127.0.0.1", port=5000)
