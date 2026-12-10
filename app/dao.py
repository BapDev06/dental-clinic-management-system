"""app/dao.py — Truy vấn tài khoản, đăng ký bệnh nhân và quản lý lịch khám bằng SQLAlchemy."""

from uuid import uuid4

from werkzeug.security import check_password_hash, generate_password_hash

from . import db
from .models.account import Account
from .models.appointments import Appointment, ClinicService, Doctor, Employee, Patient
from .models.prescriptions import Medication, Prescription, PrescriptionDetail
from .models.treatments import Treatment, TreatmentDetail


def load_account(account_id):
    return db.session.get(Account, account_id)


def load_account_by_username(username):
    return db.session.scalar(db.select(Account).where(Account.username == username))


"""Tìm kiếm tài khoản theo tên đăng nhập và xác thực mật khẩu. Nếu tài khoản tồn tại và mật khẩu đúng, trả về đối tượng Account; ngược lại, trả về None."""
def authenticate_account(username, password):
    account = load_account_by_username(username)
    if account:
        try:
            #dùng check_password_hash() để kiểm tra mật khẩu người dùng gõ với bản băm trong MySQL. Nếu đúng, trả về đối tượng Account; nếu sai, trả về None.
            if check_password_hash(account.password_hash, password):
                return account
        except ValueError:
            return None
    return None

# register_patient_account(), băm mật khẩu trước khi lưu
def register_patient_account(full_name, username, password):
    patient_id = f"BN{uuid4().hex[:16].upper()}"
    patient = Patient(id=patient_id, name=full_name)
    account = Account(
        id=f"TK{patient_id}",
        username=username,
        password_hash=generate_password_hash(password),
        role="BENH_NHAN",
        patient_id=patient_id,
    )
    db.session.add(patient)
    db.session.flush()
    db.session.add(account)
    db.session.commit()


def load_doctor_name(doctor_id):
    query = db.select(Employee.name).join(Doctor).where(Doctor.id == doctor_id)
    return db.session.scalar(query)


def _doctor_appointment_query(doctor_id):
    return (
        db.select(
            Appointment.id.label("code"),
            Patient.name.label("patient_name"),
            Appointment.patient_id.label("patient_id"),
            Patient.birth_date.label("patient_birth_date"),
            Patient.gender.label("patient_gender"),
            Appointment.date.label("date"),
            Appointment.time.label("time"),
            Appointment.status.label("status"),
            ClinicService.name.label("service_name"),
        )
        .select_from(Appointment)
        .join(Patient)
        .join(ClinicService)
        .where(Appointment.doctor_id == doctor_id)
    )


def load_waiting_appointments(doctor_id):
    query = (
        _doctor_appointment_query(doctor_id)
        .where(Appointment.status == "CHO_KHAM")
        .order_by(Appointment.date, Appointment.time, Appointment.id)
    )
    return db.session.execute(query).mappings().all()


def load_in_progress_appointments(doctor_id):
    query = (
        _doctor_appointment_query(doctor_id)
        .where(Appointment.status == "DANG_KHAM")
        .order_by(Appointment.date, Appointment.time, Appointment.id)
    )
    return db.session.execute(query).mappings().all()


def load_completed_appointments(doctor_id):
    # Chỉ liệt kê ca đã hoàn tất có phiếu của bác sĩ này để có thể quay lại kê thuốc.
    query = (
        _doctor_appointment_query(doctor_id)
        .join(Treatment, Treatment.appointment_id == Appointment.id)
        .where(Appointment.status == "DA_KHAM", Treatment.doctor_id == doctor_id)
        .order_by(Appointment.date.desc(), Appointment.time.desc(), Appointment.id)
    )
    return db.session.execute(query).mappings().all()


def load_doctor_appointment(doctor_id, appointment_id):
    query = _doctor_appointment_query(doctor_id).where(Appointment.id == appointment_id)
    return db.session.execute(query).mappings().one_or_none()


def lock_doctor_appointment(doctor_id, appointment_id):
    # Khóa bản ghi lịch trong MySQL đến khi giao dịch kết thúc.
    query = (
        db.select(Appointment)
        .where(Appointment.id == appointment_id, Appointment.doctor_id == doctor_id)
        .with_for_update()
    )
    return db.session.scalar(query)


def start_appointment(doctor_id, appointment_id):
    appointment = lock_doctor_appointment(doctor_id, appointment_id)
    if appointment is None:
        return None
    if appointment.status != "CHO_KHAM":
        return appointment.status

    appointment.status = "DANG_KHAM"
    db.session.commit()
    return "DANG_KHAM"


def load_clinic_services(service_ids=None):
    query = db.select(ClinicService).order_by(ClinicService.name, ClinicService.id)
    if service_ids is not None:
        query = query.where(ClinicService.id.in_(service_ids))
    return db.session.scalars(query).all()


def load_doctor_treatment(doctor_id, appointment_id):
    query = db.select(Treatment).where(
        Treatment.appointment_id == appointment_id, Treatment.doctor_id == doctor_id
    )
    return db.session.scalar(query)


def load_treatment_details(treatment_id):
    query = (
        db.select(
            ClinicService.name.label("service_name"),
            TreatmentDetail.quantity.label("quantity"),
            TreatmentDetail.unit_price.label("unit_price"),
        )
        .select_from(TreatmentDetail)
        .join(ClinicService)
        .where(TreatmentDetail.treatment_id == treatment_id)
        .order_by(TreatmentDetail.service_id)
    )
    return db.session.execute(query).mappings().all()


def load_patient_treatment_history(patient_id, current_appointment_id):
    # Lấy các ca đã hoàn tất của cùng bệnh nhân, kể cả khi ca cũ do bác sĩ khác thực hiện.
    query = (
        db.select(
            Treatment.id.label("code"),
            Appointment.date.label("date"),
            Employee.name.label("doctor_name"),
            Treatment.diagnosis.label("diagnosis"),
            ClinicService.name.label("service_name"),
        )
        .select_from(Treatment)
        .join(Appointment, Treatment.appointment_id == Appointment.id)
        .join(Employee, Treatment.doctor_id == Employee.id)
        .outerjoin(TreatmentDetail, TreatmentDetail.treatment_id == Treatment.id)
        .outerjoin(ClinicService, TreatmentDetail.service_id == ClinicService.id)
        .where(
            Appointment.patient_id == patient_id,
            Appointment.id != current_appointment_id,
            Appointment.status == "DA_KHAM",
        )
        .order_by(Appointment.date.desc(), Appointment.time.desc(), Treatment.id, TreatmentDetail.service_id)
    )

    # Câu JOIN trả một dòng cho mỗi dịch vụ. Gom chúng lại thành một dòng mỗi phiếu.
    history = {}
    for row in db.session.execute(query).mappings():
        item = history.setdefault(row["code"], {
            "date": row["date"], "doctor_name": row["doctor_name"],
            "diagnosis": row["diagnosis"], "services": [],
        })
        if row["service_name"] is not None:
            item["services"].append(row["service_name"])
    return list(history.values())


def load_medications(medication_ids=None, *, for_update=False):
    query = db.select(Medication).order_by(Medication.name, Medication.id)
    if medication_ids is not None:
        query = query.where(Medication.id.in_(medication_ids))
    if for_update:
        query = query.with_for_update()
    return db.session.scalars(query).all()


def load_prescription(treatment_id, *, for_update=False):
    query = db.select(Prescription).where(Prescription.treatment_id == treatment_id)
    if for_update:
        query = query.with_for_update()
    return db.session.scalar(query)


def load_prescription_details(prescription_id):
    return db.session.execute(
        db.select(
            Medication.name.label("name"), PrescriptionDetail.medication_id.label("code"),
            PrescriptionDetail.dose, PrescriptionDetail.dose_unit, PrescriptionDetail.days,
            PrescriptionDetail.quantity, PrescriptionDetail.unit_price,
        )
        .select_from(PrescriptionDetail)
        .join(Medication)
        .where(PrescriptionDetail.prescription_id == prescription_id)
        .order_by(Medication.name, Medication.id)
    ).mappings().all()
