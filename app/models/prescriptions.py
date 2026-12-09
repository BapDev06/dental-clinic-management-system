"""Ánh xạ danh mục thuốc, phiếu kê thuốc và chi tiết kê thuốc trong MySQL."""

from ..extensions import db


class Medication(db.Model):
    __tablename__ = "thuoc"

    id = db.Column("maThuoc", db.String(20), primary_key=True)
    name = db.Column("tenThuoc", db.String(150), nullable=False)
    unit = db.Column("donViTinh", db.String(30))
    price = db.Column("donGia", db.Numeric(12, 2), nullable=False)
    expires_on = db.Column("hanSuDung", db.Date)
    allowed = db.Column("duocPhepKe", db.Boolean)


class Prescription(db.Model):
    __tablename__ = "phieu_ke_thuoc"

    id = db.Column("maPhieuKT", db.String(20), primary_key=True)
    prescribed_on = db.Column("ngayKe", db.Date, nullable=False)
    instructions = db.Column("loiDan", db.Text)
    # Một phiếu điều trị chỉ liên kết với một phiếu kê thuốc.
    treatment_id = db.Column(
        "maPhieuDT", db.String(20), db.ForeignKey("phieu_dieu_tri.maPhieuDT", ondelete="CASCADE"),
        nullable=False, unique=True,
    )
    doctor_id = db.Column("maBS", db.String(20), db.ForeignKey("bac_si.maNV"), nullable=False)


class PrescriptionDetail(db.Model):
    __tablename__ = "chi_tiet_ke_thuoc"

    prescription_id = db.Column(
        "maPhieuKT", db.String(20), db.ForeignKey("phieu_ke_thuoc.maPhieuKT", ondelete="CASCADE"),
        primary_key=True,
    )
    medication_id = db.Column("maThuoc", db.String(20), db.ForeignKey("thuoc.maThuoc"), primary_key=True)
    dose = db.Column("lieuDung", db.Integer, nullable=False)
    dose_unit = db.Column("donViLieuDung", db.String(30))
    days = db.Column("soNgay", db.Integer, nullable=False)
    quantity = db.Column("soLuongCap", db.Integer, nullable=False)
    unit_price = db.Column("donGiaApDung", db.Numeric(12, 2), nullable=False)
