"""CƠ SỞ DỮ LIỆU CỦA WEB: lưu tồn kho, đơn đặt hàng, cài đặt và nhật ký (SQLite)."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime

# Giá trị cài đặt ban đầu
CAI_DAT_MAC_DINH = {"ngay": "2026-01-01", "L": 7, "phuc_vu": 95, "so_ngay_dat": 30}

BANG = """
CREATE TABLE IF NOT EXISTS ton_kho (
    medicine TEXT, region TEXT, on_hand INTEGER NOT NULL, expiry_days INTEGER NOT NULL,
    PRIMARY KEY (medicine, region));
CREATE TABLE IF NOT EXISTS don (
    id INTEGER PRIMARY KEY AUTOINCREMENT, tao_luc TEXT, ngay TEXT, trang_thai TEXT, ghi_chu TEXT);
CREATE TABLE IF NOT EXISTS don_ct (
    don_id INTEGER, medicine TEXT, region TEXT, goi_y INTEGER, duyet INTEGER);
CREATE TABLE IF NOT EXISTS cai_dat (khoa TEXT PRIMARY KEY, gia_tri TEXT);
CREATE TABLE IF NOT EXISTS nhat_ky (id INTEGER PRIMARY KEY AUTOINCREMENT, luc TEXT, noi_dung TEXT);
"""


def bay_gio():
    return datetime.now().strftime("%d/%m/%Y %H:%M")


class KhoDuLieu:
    def __init__(self, duong_dan):
        self.duong_dan = duong_dan
        duong_dan.parent.mkdir(parents=True, exist_ok=True)
        with self.mo() as db:
            db.executescript(BANG)

    @contextmanager
    def mo(self):
        """Mở kết nối; tự lưu nếu thành công, tự hủy thay đổi nếu có lỗi."""
        db = sqlite3.connect(self.duong_dan)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def ghi_nhat_ky(db, noi_dung):
        db.execute("INSERT INTO nhat_ky (luc, noi_dung) VALUES (?, ?)", (bay_gio(), noi_dung))

    # ---------- Khởi tạo ----------
    def nap_ton_ban_dau(self, ton, xoa_cu=False):
        """Nạp tồn kho từ file dữ liệu. xoa_cu=True thì xóa cả đơn hàng và cài đặt."""
        with self.mo() as db:
            if xoa_cu:
                for bang in ("ton_kho", "don", "don_ct", "cai_dat", "nhat_ky"):
                    db.execute(f"DELETE FROM {bang}")
            if db.execute("SELECT COUNT(*) FROM ton_kho").fetchone()[0] == 0:
                db.executemany("INSERT INTO ton_kho VALUES (?, ?, ?, ?)", ton)
                self.ghi_nhat_ky(db, "Nạp tồn kho ngày 31/12/2025 từ file dữ liệu")

    # ---------- Cài đặt ----------
    def doc_cai_dat(self):
        kq = dict(CAI_DAT_MAC_DINH)
        with self.mo() as db:
            for d in db.execute("SELECT * FROM cai_dat"):
                kq[d["khoa"]] = d["gia_tri"] if d["khoa"] == "ngay" else int(d["gia_tri"])
        return kq

    def luu_cai_dat(self, moi):
        with self.mo() as db:
            db.executemany("INSERT OR REPLACE INTO cai_dat VALUES (?, ?)", [(k, str(v)) for k, v in moi.items()])
            self.ghi_nhat_ky(db, f"Đổi cài đặt: giao hàng {moi['L']} ngày, mức phục vụ {moi['phuc_vu']}%, "
                                 f"đặt đủ {moi['so_ngay_dat']} ngày")

    # ---------- Tồn kho ----------
    def doc_ton(self):
        """Tồn kho hiện có, kèm hàng đang về từ các đơn chờ giao."""
        with self.mo() as db:
            return [dict(d) for d in db.execute("""
                SELECT t.*, COALESCE((SELECT SUM(c.duyet) FROM don_ct c JOIN don d ON d.id = c.don_id
                    WHERE d.trang_thai = 'Chờ giao' AND c.medicine = t.medicine AND c.region = t.region), 0) AS in_transit
                FROM ton_kho t""")]

    def sua_ton(self, medicine, region, on_hand, expiry_days):
        with self.mo() as db:
            cu = db.execute("SELECT * FROM ton_kho WHERE medicine=? AND region=?", (medicine, region)).fetchone()
            if cu is None:
                return False
            db.execute("UPDATE ton_kho SET on_hand=?, expiry_days=? WHERE medicine=? AND region=?",
                       (on_hand, expiry_days, medicine, region))
            self.ghi_nhat_ky(db, f"Sửa tồn {medicine} ({region}): {cu['on_hand']} thành {on_hand}, "
                                 f"hạn còn {expiry_days} ngày")
            return True

    # ---------- Đơn đặt hàng ----------
    def tao_don(self, ngay, ghi_chu, cac_dong):
        with self.mo() as db:
            ma = db.execute("INSERT INTO don (tao_luc, ngay, trang_thai, ghi_chu) VALUES (?, ?, 'Chờ giao', ?)",
                            (bay_gio(), ngay, ghi_chu)).lastrowid
            db.executemany("INSERT INTO don_ct VALUES (?, ?, ?, ?, ?)", [(ma, *d) for d in cac_dong])
            self.ghi_nhat_ky(db, f"Tạo đơn số {ma} gồm {len(cac_dong)} mặt hàng")
            return ma

    def doc_don(self):
        with self.mo() as db:
            cac_don = [dict(d) for d in db.execute("SELECT * FROM don ORDER BY id DESC")]
            for d in cac_don:
                d["dong"] = [dict(x) for x in db.execute("SELECT * FROM don_ct WHERE don_id=?", (d["id"],))]
            return cac_don

    def ket_thuc_don(self, ma, trang_thai):
        """Chuyển đơn đang chờ sang 'Đã nhận' (cộng vào tồn kho) hoặc 'Đã hủy'."""
        with self.mo() as db:
            sua = db.execute("UPDATE don SET trang_thai=? WHERE id=? AND trang_thai='Chờ giao'", (trang_thai, ma))
            if sua.rowcount == 0:
                return False
            if trang_thai == "Đã nhận":
                for d in db.execute("SELECT * FROM don_ct WHERE don_id=?", (ma,)).fetchall():
                    db.execute("UPDATE ton_kho SET on_hand = on_hand + ? WHERE medicine=? AND region=?",
                               (d["duyet"], d["medicine"], d["region"]))
            self.ghi_nhat_ky(db, f"Đơn số {ma}: {trang_thai.lower()}")
            return True

    def doc_nhat_ky(self, so_dong=30):
        with self.mo() as db:
            return [dict(d) for d in db.execute("SELECT * FROM nhat_ky ORDER BY id DESC LIMIT ?", (so_dong,))]
