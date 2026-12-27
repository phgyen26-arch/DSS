# Hệ hỗ trợ ra quyết định đặt hàng và quản lý tồn kho thuốc

## Cấu trúc thư mục
```
DSS_dat_hang_thuoc/
├── data/
│   ├── 1_du_lieu_goc/     file Excel gốc, không sửa
│   ├── 2_da_xu_ly/        dữ liệu sạch theo ngày và theo tháng (bước 2)
│   ├── 3_ket_qua/         dự báo, gợi ý đặt hàng, bảng so sánh (bước 4, 5)
│   └── 4_ung_dung/        cơ sở dữ liệu của web (tự tạo khi chạy)
├── mo_hinh/
│   ├── baseline.py        mốc so sánh: chỉ số mùa vụ
│   ├── holt_winters.py    thuật toán 1
│   ├── sarima.py          thuật toán 2
│   ├── prophet_model.py   thuật toán 3
│   ├── ton_kho.py         tồn kho an toàn, điểm đặt hàng, lượng đặt
│   └── chung.py           hàm dùng chung
├── notebooks/             các bước 2, 3, 4, 5
├── web/
│   ├── app.py             máy chủ web (Flask)
│   ├── co_so_du_lieu.py   lưu tồn kho, đơn hàng, cài đặt (SQLite)
│   ├── templates/         khung trang HTML
│   └── static/            giao diện (CSS, JavaScript)
├── chay_web.bat           bấm đúp để mở web
├── requirements.txt       danh sách thư viện
└── HUONG_DAN.md
```

## Cách chạy (Python 3.11)
1. Giải nén, mở thư mục `DSS_dat_hang_thuoc` bằng VS Code.
2. Cài thư viện (một lần): `py -3.11 -m pip install -r requirements.txt`
3. Mở `notebooks/buoc4_du_bao.ipynb`, chọn kernel Python 3.11, bấm **Run All**.
4. Mở `notebooks/buoc5_ton_kho_dat_hang.ipynb`, bấm **Run All**.
5. Mở web: bấm đúp `chay_web.bat`, hoặc chạy `py -3.11 web/app.py`. Trình duyệt tự mở http://127.0.0.1:5000

Bước 4 và 5 phải chạy trước khi mở web. Muốn dừng web, đóng cửa sổ `chay_web.bat`.
Trước khi thuyết trình, vào **Mô hình và cài đặt** rồi bấm **Đặt lại dữ liệu**. Kết quả của bước 2 đã có sẵn.
Không di chuyển hay đổi tên các thư mục, vì code tìm file theo cấu trúc này.
Nếu sửa file trong `mo_hinh`, bấm **Restart** notebook để nhận code mới.

## Giả định
Giao hàng 7 ngày, mức phục vụ 95%, mỗi lần đặt đủ bán 30 ngày. Bộ dữ liệu có đặc điểm của dữ liệu mô phỏng.
