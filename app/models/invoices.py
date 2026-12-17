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
