"""database/seed_demo.py — Nhập và bổ sung dữ liệu demo cho 15 bảng bằng python -m database.seed_demo."""

from datetime import date, datetime, time
from decimal import Decimal
from getpass import getpass

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from app import create_app
from app.extensions import db


DOCTORS = (
    ("BS01", "Ngô Nhật Tuấn", "TKBS01", "ngonhattuan"),
    ("BS02", "Lương Thanh Tuấn", "TKBS02", "luongthanhtuan"),
)

CASHIER = ("TN01", "Lê Nhân Nghĩa")
MANAGER = ("QL01", "Lương Nhật Nghĩa")

PATIENTS = (
    ("BN01", "Lê Hà"),
    ("BN02", "Trần Minh"),
    ("BN03", "Nguyễn An"),
)

# Hồ sơ demo, địa chỉ và thông tin liên lạc minh họa dùng miền .invalid.
PATIENT_DETAILS = (
    ("BN01", "Nữ", "Địa chỉ demo 01", "0000000001", "bn01@nhakhoatnt.invalid", date(2006, 7, 31)),
    ("BN02", "Nam", "Địa chỉ demo 02", "0000000002", "bn02@nhakhoatnt.invalid", date(2000, 3, 12)),
    ("BN03", "Nam", "Địa chỉ demo 03", "0000000003", "bn03@nhakhoatnt.invalid", date(1999, 9, 18)),
)

STAFF_DETAILS = (
    ("BS01", "Nam", "Địa chỉ demo 11", "0000000011", "bs01@nhakhoatnt.invalid", date(1990, 4, 15)),
    ("BS02", "Nam", "Địa chỉ demo 12", "0000000012", "bs02@nhakhoatnt.invalid", date(1992, 6, 20)),
    ("TN01", "Nam", "Địa chỉ demo 13", "0000000013", "tn01@nhakhoatnt.invalid", date(1999, 8, 5)),
    ("QL01", "Nam", "Địa chỉ demo 14", "0000000014", "ql01@nhakhoatnt.invalid", date(1988, 10, 21)),
)
STAFF_START_DATE = date(2026, 11, 1)

ACCOUNT_ROLES = (
    *((account_id, username, "BAC_SI", None, doctor_id)
      for doctor_id, _, account_id, username in DOCTORS),
    ("TKTN01", "thungan01", "THU_NGAN", None, CASHIER[0]),
    ("TKQL01", "quanly01", "QUAN_LY", None, MANAGER[0]),
    ("TKBN01", "benhnhan01", "BENH_NHAN", "BN01", None),
    ("TKBN02", "benhnhan02", "BENH_NHAN", "BN02", None),
    ("TKBN03", "benhnhan03", "BENH_NHAN", "BN03", None),
)

SERVICES = (
    ("DV01", "Khám & Tư vấn tổng quát", 100_000),  # Công khám
    ("DV02", "Cạo vôi răng & Đánh bóng", 300_000),
    ("DV03", "Niềng răng & Chỉnh nha", 25_000_000),
    ("DV04", "Nhổ răng", 500_000),
    ("DV05", "Tẩy trắng răng", 2_000_000),
    ("DV06", "Trám răng", 300_000),
)

MOCKUP_DATE = date(2026, 11, 25)
APPOINTMENTS = (
    # LK103 dùng giờ và trạng thái từ Danh sách khám và Quản lý lịch.
    ("LK101", MOCKUP_DATE, time(8), "CHO_XAC_NHAN", "BN03", "DV02", "BS01", None),
    ("LK102", MOCKUP_DATE, time(9), "DA_XAC_NHAN", "BN03", "DV02", "BS01", CASHIER[0]),
    ("LK103", MOCKUP_DATE, time(10), "CHO_KHAM", "BN02", "DV01", "BS01", CASHIER[0]),
    ("LK104", MOCKUP_DATE, time(13), "DANG_KHAM", "BN01", "DV01", "BS01", CASHIER[0]),
    ("LK105", date(2026, 11, 18), time(14), "DA_KHAM", "BN03", "DV05", "BS01", CASHIER[0]),
    ("LK106", MOCKUP_DATE, time(11), "CHO_KHAM", "BN03", "DV01", "BS02", CASHIER[0]),
    # Ca bổ sung cho hóa đơn chưa thanh toán, giữ LK104 là ca đang khám.
    ("LK107", MOCKUP_DATE, time(15), "DA_KHAM", "BN01", "DV01", "BS01", CASHIER[0]),
)

MEDICINES = (
    ("MT01", "Paracetamol", "Viên", 1_000, date(2027, 12, 31), True),
    ("MT02", "Ibuprofen", "Viên", 2_000, date(2027, 9, 30), True),
    ("MT03", "Chlorhexidine gluconate dạng súc miệng", "Chai", 60_000, date(2028, 6, 30), True),
    ("MT04", "Thuốc kiểm thử hết hạn", "Viên", 1_000, date(2025, 12, 31), True),
    ("MT05", "Thuốc kiểm thử không được kê", "Viên", 1_000, date(2030, 12, 31), False),
)


def insert_missing(conn, table, columns, rows, *, identity=None, key_count=1):
    """Giữ dữ liệu đã có. Báo lỗi nếu mã thuộc một đối tượng khác."""
    keys = columns[:key_count]
    selected = identity or keys[0]
    condition = " AND ".join(f"{key} = :{key}" for key in keys)
    lookup = text(f"SELECT {selected} FROM {table} WHERE {condition}")
    column_names = ", ".join(columns)
    values = ", ".join(f":{column}" for column in columns)
    insert = text(f"INSERT INTO {table} ({column_names}) VALUES ({values})")
    added = 0
    for row in rows:
        fields = dict(zip(columns, row, strict=True))
        existing = conn.execute(lookup, {key: fields[key] for key in keys}).one_or_none()
        if existing is None:
            conn.execute(insert, fields)
            added += 1
        elif existing[0] != fields[selected]:
            code = "/".join(str(fields[key]) for key in keys)
            raise ValueError(f"Mã {code} trong bảng {table} đã thuộc bản ghi khác.")
    return added


def add_accounts(conn):
    lookup = text(
        "SELECT maTK, tenTK, vaiTro, maBN, maNV FROM tai_khoan "
        "WHERE maTK = :id OR tenTK = :username OR maBN = :patient_id OR maNV = :employee_id"
    )
    insert = text(
        "INSERT INTO tai_khoan (maTK, tenTK, matKhau, vaiTro, maBN, maNV) "
        "VALUES (:id, :username, :password_hash, :role, :patient_id, :employee_id)"
    )
    added = 0
    for account_id, username, role, patient_id, employee_id in ACCOUNT_ROLES:
        fields = {
            "id": account_id, "username": username, "role": role,
            "patient_id": patient_id, "employee_id": employee_id,
        }
        existing = conn.execute(lookup, fields).all()
        if existing:
            if existing != [(account_id, username, role, patient_id, employee_id)]:
                raise ValueError(f"Tài khoản {username} hoặc hồ sơ liên kết đã được sử dụng.")
            continue
        password = getpass(f"Tạo mật khẩu cục bộ cho {username}: ")
        if not password or password != getpass("Nhập lại mật khẩu: "):
            raise ValueError(f"Mật khẩu của {username} bị trống hoặc không khớp.")
        conn.execute(insert, {**fields, "password_hash": generate_password_hash(password)})
        added += 1
    return added


def add_history(conn):
    expected = {"LK105": ("DA_KHAM", "BS01"), "LK107": ("DA_KHAM", "BS01")}
    for code, (status, doctor_id) in expected.items():
        appointment = conn.execute(
            text("SELECT trangThai, maBS FROM lich_kham WHERE maLK = :code"), {"code": code}
        ).one()
        if appointment != (status, doctor_id):
            raise ValueError(f"Lịch {code} cần là ca đã khám của {doctor_id} để tạo hồ sơ demo.")

    added = {
        "thong_bao_xac_nhan": insert_missing(
            conn, "thong_bao_xac_nhan", ("maTB", "noiDung", "kenhGui", "ngayGui", "maLK"),
            (
                ("TB02", "Lịch khám LK102 đã được xác nhận.", "Email", MOCKUP_DATE, "LK102"),
                ("TB03", "Lịch khám LK103 đã được xác nhận.", "SMS", MOCKUP_DATE, "LK103"),
            ),
            identity="maLK",
        ),
        "phieu_dieu_tri": insert_missing(
            conn, "phieu_dieu_tri",
            ("maPhieuDT", "chanDoan", "huongDieuTri", "ghiChu", "maLK", "maBS"),
            (
                ("DT05", "Ca demo tẩy trắng răng", "Tẩy trắng răng", None, "LK105", "BS01"),
                ("DT07", "Ca demo trám răng", "Trám răng", None, "LK107", "BS01"),
            ),
            identity="maLK",
        ),
        "chi_tiet_dieu_tri": insert_missing(
            conn, "chi_tiet_dieu_tri", ("maPhieuDT", "maDV", "soLuong", "donGiaApDung"),
            (("DT05", "DV01", 1, 100_000), ("DT05", "DV05", 1, 2_000_000),
             ("DT07", "DV01", 1, 100_000), ("DT07", "DV06", 1, 300_000)),
            key_count=2,
        ),
        "phieu_ke_thuoc": insert_missing(
            conn, "phieu_ke_thuoc", ("maPhieuKT", "ngayKe", "loiDan", "maPhieuDT", "maBS"),
            (("KT07", MOCKUP_DATE, "Phiếu chỉ dùng để kiểm thử phần mềm.", "DT07", "BS01"),),
            identity="maPhieuDT",
        ),
        "chi_tiet_ke_thuoc": insert_missing(
            conn, "chi_tiet_ke_thuoc",
            ("maPhieuKT", "maThuoc", "lieuDung", "donViLieuDung", "soNgay", "soLuongCap", "donGiaApDung"),
            (("KT07", "MT01", 2, "lần/ngày", 15, 30, 1_000),), key_count=2,
        ),
    }
    added["phieu_hoa_don_thanh_toan"] = add_invoices(conn)
    return added


def add_invoices(conn):
    service_total = text(
        "SELECT COALESCE(SUM(soLuong * donGiaApDung), 0) FROM chi_tiet_dieu_tri "
        "WHERE maPhieuDT = :treatment"
    )
    medicine_total = text(
        "SELECT COALESCE(SUM(c.soLuongCap * c.donGiaApDung), 0) "
        "FROM chi_tiet_ke_thuoc c JOIN phieu_ke_thuoc p ON p.maPhieuKT = c.maPhieuKT "
        "WHERE p.maPhieuDT = :treatment"
    )
    invoices = []
    for code, treatment, issued, payment_method, paid_at in (
        ("HD05", "DT05", date(2026, 11, 18), "TienMat", datetime(2026, 11, 18, 15)),
        ("HD07", "DT07", MOCKUP_DATE, None, None),
    ):
        services = conn.execute(service_total, {"treatment": treatment}).scalar_one()
        medicines = conn.execute(medicine_total, {"treatment": treatment}).scalar_one()
        vat = ((services + medicines) * Decimal("0.10")).quantize(Decimal("0.01"))
        status = "DaThanhToan" if paid_at else "ChuaThanhToan"
        invoices.append((
            code, issued, services, medicines, vat, payment_method,
            status, paid_at, treatment, CASHIER[0],
        ))
    return insert_missing(
        conn, "phieu_hoa_don_thanh_toan",
        ("maPhieuHDTT", "ngayLap", "tienDichVu", "tienThuoc", "thueVAT",
         "phuongThucThanhToan", "trangThaiThanhToan", "thoiDiemThanhToan", "maPhieuDT", "maThuNgan"),
        invoices, identity="maPhieuDT",
    )


def seed_demo(conn):
    staff = [(doctor_id, name) for doctor_id, name, _, _ in DOCTORS] + [CASHIER, MANAGER]
    added = {
        "nhan_vien": insert_missing(
            conn, "nhan_vien", ("maNV", "hoTen"), staff, identity="hoTen",
        ),
        "bac_si": insert_missing(
            conn, "bac_si", ("maNV",), ((doctor_id,) for doctor_id, _, _, _ in DOCTORS),
        ),
        "thu_ngan": insert_missing(conn, "thu_ngan", ("maNV",), ((CASHIER[0],),)),
        "quan_ly": insert_missing(conn, "quan_ly", ("maNV",), ((MANAGER[0],),)),
        "benh_nhan": insert_missing(
            conn, "benh_nhan", ("maBN", "hoTen"), PATIENTS, identity="hoTen",
        ),
        "dich_vu": insert_missing(
            conn, "dich_vu", ("maDV", "tenDichVu", "chiPhi"), SERVICES, identity="tenDichVu",
        ),
        "thuoc": insert_missing(
            conn, "thuoc", ("maThuoc", "tenThuoc", "donViTinh", "donGia", "hanSuDung", "duocPhepKe"),
            MEDICINES, identity="tenThuoc",
        ),
        "lich_kham": insert_missing(
            conn, "lich_kham",
            ("maLK", "ngayKham", "gioKham", "trangThai", "maBN", "maDV", "maBS", "maThuNgan"),
            APPOINTMENTS, identity="maBN",
        ),
    }
    added.update(add_history(conn))
    added["tai_khoan"] = add_accounts(conn)
    return added


def fill_missing_fields(conn, table, keys, columns, rows):
    """Chỉ bổ sung ô NULL cho các bản ghi demo được chỉ định."""
    assignments = ", ".join(f"{column} = COALESCE({column}, :{column})" for column in columns)
    key_condition = " AND ".join(f"{key} = :{key}" for key in keys)
    null_condition = " OR ".join(f"{column} IS NULL" for column in columns)
    update = text(f"UPDATE {table} SET {assignments} WHERE {key_condition} AND ({null_condition})")
    parameters = [dict(zip(keys + columns, row, strict=True)) for row in rows]
    return conn.execute(update, parameters).rowcount


def complete_demo_details(conn):
    contact_columns = ("gioiTinh", "diaChi", "SDT", "email", "ngaySinh")
    completed = {
        "benh_nhan": fill_missing_fields(conn, "benh_nhan", ("maBN",), contact_columns, PATIENT_DETAILS),
        "nhan_vien": fill_missing_fields(
            conn, "nhan_vien", ("maNV",), contact_columns + ("ngayVaoLam",),
            ((*profile, STAFF_START_DATE) for profile in STAFF_DETAILS),
        ),
        "bac_si": fill_missing_fields(
            conn, "bac_si", ("maNV",), ("bangCap", "kinhNghiem"),
            (("BS01", "Bằng cấp minh họa (demo)", 6), ("BS02", "Bằng cấp minh họa (demo)", 4)),
        ),
        "thu_ngan": fill_missing_fields(
            conn, "thu_ngan", ("maNV",), ("caLamViec",), ((CASHIER[0], "Ca hành chính"),),
        ),
        "quan_ly": fill_missing_fields(
            conn, "quan_ly", ("maNV",), ("ngayBoNhiem",), ((MANAGER[0], STAFF_START_DATE),),
        ),
        "phieu_dieu_tri": fill_missing_fields(
            conn, "phieu_dieu_tri", ("maPhieuDT",), ("ghiChu",),
            (("DT05", "Ghi chú ca tẩy trắng dùng để demo."), ("DT07", "Ghi chú ca trám răng dùng để demo.")),
        ),
        "chi_tiet_dieu_tri": fill_missing_fields(
            conn, "chi_tiet_dieu_tri", ("maPhieuDT", "maDV"), ("ghiChu",),
            (("DT05", "DV01", "Công khám"), ("DT05", "DV05", "Dịch vụ demo"),
             ("DT07", "DV01", "Công khám"), ("DT07", "DV06", "Dịch vụ demo")),
        ),
        "phieu_hoa_don_thanh_toan": fill_missing_fields(
            conn, "phieu_hoa_don_thanh_toan", ("maPhieuHDTT",), ("phuongThucThanhToan",),
            (("HD07", "TienMat"),),
        ),
    }
    completed["lich_kham"] = conn.execute(
        text(
            "UPDATE lich_kham SET maThuNgan = :cashier "
            "WHERE maLK IN ('LK102', 'LK103', 'LK104', 'LK105', 'LK106', 'LK107') "
            "AND trangThai IN ('DA_XAC_NHAN', 'CHO_KHAM', 'DANG_KHAM', 'DA_KHAM') "
            "AND maThuNgan IS NULL"
        ),
        {"cashier": CASHIER[0]},
    ).rowcount
    return completed


def main():
    with create_app().app_context():
        if db.engine.url.host not in {"localhost", "127.0.0.1", "::1"}:
            raise SystemExit("Chỉ dùng script demo với MySQL local.")
        try:
            with db.engine.begin() as conn:
                database_name = conn.execute(text("SELECT DATABASE()")).scalar_one()
                print(f"Đang nhập dữ liệu demo vào MySQL local: {database_name}")
                added_by_table = seed_demo(conn)
                completed_by_table = complete_demo_details(conn)
        except ValueError as error:
            raise SystemExit(f"Đã hủy nhập dữ liệu. {error}") from None
        except IntegrityError:
            raise SystemExit("Đã hủy nhập dữ liệu vì bản ghi xung đột với khóa hoặc ràng buộc MySQL.") from None

    for table, count in added_by_table.items():
        completed = completed_by_table.get(table, 0)
        print(f"{table}: thêm {count} bản ghi, bổ sung {completed} bản ghi đã có.")


if __name__ == "__main__":
    main()
