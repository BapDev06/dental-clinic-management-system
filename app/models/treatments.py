"""Ánh xạ phiếu điều trị và chi tiết dịch vụ theo lược đồ MySQL."""
"""Code by: Ngo Nhat Tuan"""

from ..extensions import db


class Treatment(db.Model):
    __tablename__ = "phieu_dieu_tri"

    id = db.Column("maPhieuDT", db.String(20), primary_key=True)
    diagnosis = db.Column("chanDoan", db.Text)
    plan = db.Column("huongDieuTri", db.Text)
    notes = db.Column("ghiChu", db.Text)
    # Ràng buộc UNIQUE bảo đảm mỗi lịch khám có tối đa một phiếu.
    appointment_id = db.Column(
        "maLK", db.String(20), db.ForeignKey("lich_kham.maLK"), nullable=False, unique=True
    )
    doctor_id = db.Column("maBS", db.String(20), db.ForeignKey("bac_si.maNV"), nullable=False)


class TreatmentDetail(db.Model):
    __tablename__ = "chi_tiet_dieu_tri"

    # Khóa ghép ngăn lặp cùng một dịch vụ trong một phiếu.
    treatment_id = db.Column(
        "maPhieuDT", db.String(20), db.ForeignKey("phieu_dieu_tri.maPhieuDT", ondelete="CASCADE"),
        primary_key=True,
    )
    service_id = db.Column("maDV", db.String(20), db.ForeignKey("dich_vu.maDV"), primary_key=True)
    quantity = db.Column("soLuong", db.Integer, nullable=False)
    unit_price = db.Column("donGiaApDung", db.Numeric(12, 2), nullable=False)
    notes = db.Column("ghiChu", db.Text)
