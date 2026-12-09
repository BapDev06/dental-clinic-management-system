"""app/models/appointments.py — Ánh xạ lịch khám, bác sĩ, nhân viên, bệnh nhân và dịch vụ trong MySQL."""
"""Code by: Ngo Nhat Tuan"""

from ..extensions import db


class Employee(db.Model):
    __tablename__ = "nhan_vien"

    id = db.Column("maNV", db.String(20), primary_key=True)
    name = db.Column("hoTen", db.String(100), nullable=False)


class Doctor(db.Model):
    __tablename__ = "bac_si"

    id = db.Column("maNV", db.String(20), db.ForeignKey("nhan_vien.maNV"), primary_key=True)


class Patient(db.Model):
    __tablename__ = "benh_nhan"

    id = db.Column("maBN", db.String(20), primary_key=True)
    name = db.Column("hoTen", db.String(100), nullable=False)
    birth_date = db.Column("ngaySinh", db.Date)
    gender = db.Column("gioiTinh", db.String(10))


class ClinicService(db.Model):
    __tablename__ = "dich_vu"

    id = db.Column("maDV", db.String(20), primary_key=True)
    name = db.Column("tenDichVu", db.String(150), nullable=False)
    price = db.Column("chiPhi", db.Numeric(12, 2), nullable=False)


class Appointment(db.Model):
    __tablename__ = "lich_kham"

    id = db.Column("maLK", db.String(20), primary_key=True)
    date = db.Column("ngayKham", db.Date, nullable=False)
    time = db.Column("gioKham", db.Time, nullable=False)
    status = db.Column("trangThai", db.String(30), nullable=False)
    patient_id = db.Column("maBN", db.String(20), db.ForeignKey("benh_nhan.maBN"), nullable=False)
    service_id = db.Column("maDV", db.String(20), db.ForeignKey("dich_vu.maDV"), nullable=False)
    doctor_id = db.Column("maBS", db.String(20), db.ForeignKey("bac_si.maNV"))
