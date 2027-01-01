"""app/models/appointments.py — Ánh xạ lịch khám, bác sĩ, nhân viên, bệnh nhân và dịch vụ trong MySQL."""
"""Code by: Ngo Nhat Tuan"""

from .. import db


class Employee(db.Model):
    __tablename__ = "nhan_vien"

    id = db.Column("maNV", db.String(20), primary_key=True)
    name = db.Column("hoTen", db.String(100), nullable=False)


class Doctor(db.Model):
    __tablename__ = "bac_si"

    id = db.Column("maNV", db.String(20), db.ForeignKey("nhan_vien.maNV"), primary_key=True)
    employee = db.relationship("Employee", backref=db.backref("doctor", uselist=False))


class Patient(db.Model):
    __tablename__ = "benh_nhan"

    id = db.Column("maBN", db.String(20), primary_key=True)
    name = db.Column("hoTen", db.String(100), nullable=False)
    birth_date = db.Column("ngaySinh", db.Date)
    gender = db.Column("gioiTinh", db.String(10))
    # Dùng chung cho hồ sơ bệnh nhân và biểu mẫu đặt lịch ở lần đăng nhập sau.
    phone = db.Column("SDT", db.String(15))
    email = db.Column("email", db.String(100))
    address = db.Column("diaChi", db.String(255))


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
    # Cột đã có trong lich_kham, để trống khi chưa có thu ngân xử lý.
    cashier_id = db.Column("maThuNgan", db.String(20))

    patient = db.relationship("Patient", backref="appointments")
    service_items = db.relationship(
        "AppointmentService", backref="appointment", cascade="all, delete-orphan"
    )
    doctor_assignments = db.relationship(
        "AppointmentDoctor", backref="appointment", cascade="all, delete-orphan"
    )


class AppointmentService(db.Model):
    __tablename__ = "lich_kham_dich_vu"

    appointment_id = db.Column(
        "maLK", db.String(20), db.ForeignKey("lich_kham.maLK", ondelete="CASCADE"), primary_key=True
    )
    service_id = db.Column(
        "maDV", db.String(20), db.ForeignKey("dich_vu.maDV"), primary_key=True
    )

    service = db.relationship("ClinicService")


class AppointmentDoctor(db.Model):
    __tablename__ = "lich_kham_bac_si"

    appointment_id = db.Column(
        "maLK", db.String(20), db.ForeignKey("lich_kham.maLK", ondelete="CASCADE"), primary_key=True
    )
    doctor_id = db.Column(
        "maBS", db.String(20), db.ForeignKey("bac_si.maNV"), primary_key=True
    )

    doctor = db.relationship("Doctor")
