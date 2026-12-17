"""Các cột hóa đơn bác sĩ cần đọc khi kiểm tra quyền lập đơn thuốc."""

from .. import db


class Invoice(db.Model):
    __tablename__ = "phieu_hoa_don_thanh_toan"

    id = db.Column("maPhieuHDTT", db.String(20), primary_key=True)
    treatment_id = db.Column(
        "maPhieuDT", db.String(20), db.ForeignKey("phieu_dieu_tri.maPhieuDT"),
        nullable=False, unique=True,
    )
    payment_status = db.Column(
        "trangThaiThanhToan", db.Enum("ChuaThanhToan", "DaThanhToan"), nullable=False,
    )

    # NN - Ngày thu ngân lập hóa đơn.
    issued_on = db.Column("ngayLap", db.Date, nullable=False)

    # Ba khoản tiền được chốt tại thời điểm lập hóa đơn.
    service_total = db.Column("tienDichVu", db.Numeric(12, 2), nullable=False)
    medicine_total = db.Column("tienThuoc", db.Numeric(12, 2), nullable=False)
    vat = db.Column("thueVAT", db.Numeric(12, 2), nullable=False)

    # Trong schema của nhóm, MySQL tự tính cột này.
    total = db.Column(
        "tongThanhToan",
        db.Numeric(13, 2),
        db.Computed("tienDichVu + tienThuoc + thueVAT", persisted=True)
    )

    payment_method = db.Column(
        "phuongThucThanhToan",
        db.Enum("TienMat", "ChuyenKhoan")
    )
    paid_at = db.Column("thoiDiemThanhToan", db.DateTime)
    cashier_id = db.Column("maThuNgan", db.String(20), nullable=False)
