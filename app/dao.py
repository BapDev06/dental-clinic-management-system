"""app/dao.py — Truy vấn tài khoản, đăng ký bệnh nhân và quản lý lịch khám bằng SQLAlchemy."""

from sqlalchemy.exc import IntegrityError, OperationalError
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


def _next_registration_id(model, prefix):
    # Chọn mã số còn trống. Mã UUID đã lưu không chiếm số thứ tự.
    used_ids = {code.upper() for code in db.session.scalars(db.select(model.id))}
    number = 1
    while f"{prefix}{number:02d}" in used_ids:
        number += 1
    return f"{prefix}{number:02d}"


def register_patient_account(full_name, username, password):
    password_hash = generate_password_hash(password)

    for attempt in range(3):
        try:
            # Cấp mã bệnh nhân và tài khoản riêng theo cùng quy ước với bộ seed.
            patient = Patient(id=_next_registration_id(Patient, "BN"), name=full_name)
            account = Account(
                id=_next_registration_id(Account, "TK"),
                username=username,
                password_hash=password_hash,
                role="benh-nhan",
                patient_id=patient.id,
            )
            # Ghi bệnh nhân trước để thỏa khóa ngoại. Hai bản ghi được commit cùng nhau.
            db.session.add(patient)
            db.session.flush()
            db.session.add(account)
            db.session.commit()
            return
        except (IntegrityError, OperationalError) as error:
            db.session.rollback()
            # MySQL báo trùng khóa hoặc deadlock nếu yêu cầu khác vừa chọn cùng mã.
            if error.orig.args[0] not in (1062, 1213) or attempt == 2:
                raise
            if load_account_by_username(username) is not None:
                raise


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

# ThanhTuan - Bệnh nhân
def get_patient_by_account(account):
    """Lấy hồ sơ Bệnh nhân tương ứng với tài khoản đang đăng nhập"""
    if not account:
        return None
    if getattr(account, "patient_id", None):
        return db.session.get(Patient, account.patient_id)
    if getattr(account, "patient", None):
        return account.patient
    if hasattr(Patient, "account_id"):
        p = db.session.scalar(db.select(Patient).where(Patient.account_id == account.id))
        if p:
            return p
    return db.session.get(Patient, account.id)


def load_doctor_name(doctor_id):
    """Lấy họ tên bác sĩ từ bảng Employee theo doctor_id"""
    if not doctor_id:
        return None
    query = (
        db.select(Employee.name)
        .select_from(Doctor)
        .join(Employee, Doctor.id == Employee.id)
        .where(Doctor.id == doctor_id)
    )
    return db.session.scalar(query)


def load_doctors_with_name():
    """Lấy danh sách bác sĩ kèm họ tên từ bảng Employee"""
    query = (
        db.select(Doctor.id.label("id"), Employee.name.label("name"))
        .select_from(Doctor)
        .join(Employee, Doctor.id == Employee.id)
        .order_by(Employee.name)
    )
    return db.session.execute(query).mappings().all()


def load_patient_appointments(account):
    """Lấy danh sách lịch hẹn, gom các dịch vụ cùng lần đặt (cùng ngày/giờ/bác sĩ/trạng thái) thành 1 dòng"""
    patient = get_patient_by_account(account)
    if not patient:
        return []
    query = (
        db.select(
            Appointment.id.label("id"),
            Appointment.date.label("date"),
            Appointment.time.label("time"),
            Appointment.status.label("status"),
            Appointment.doctor_id.label("doctor_id"),
            Employee.name.label("doctor_name"),
            ClinicService.name.label("service_name"),
        )
        .select_from(Appointment)
        .outerjoin(Doctor, Appointment.doctor_id == Doctor.id)
        .outerjoin(Employee, Doctor.id == Employee.id)
        .outerjoin(ClinicService, Appointment.service_id == ClinicService.id)
        .where(Appointment.patient_id == patient.id)
        .order_by(Appointment.date.desc(), Appointment.time.desc(), Appointment.id.asc())
    )
    rows = db.session.execute(query).mappings().all()

    grouped = []
    group_map = {}
    for r in rows:
        key = (r["date"], r["time"], r["doctor_id"], r["status"])
        if key not in group_map:
            item = {
                "id": r["id"],
                "date": r["date"],
                "time": r["time"],
                "status": r["status"],
                "doctor_name": r["doctor_name"],
                "services": [r["service_name"]] if r["service_name"] else [],
            }
            group_map[key] = item
            grouped.append(item)
        else:
            item = group_map[key]
            if r["service_name"] and r["service_name"] not in item["services"]:
                item["services"].append(r["service_name"])

    for item in grouped:
        item["service_name"] = ", ".join(item["services"]) if item["services"] else "-"

    return grouped


def load_latest_patient_invoice(account):
    """Chỉ trả về hóa đơn khi tất cả dịch vụ trong lần khám gần nhất đã khám xong (DA_KHAM)"""
    patient = get_patient_by_account(account)
    if not patient:
        return None

    latest_slot = db.session.execute(
        db.select(Appointment.date, Appointment.time, Appointment.doctor_id)
        .where(
            Appointment.patient_id == patient.id,
            Appointment.status != "DA_HUY",
        )
        .order_by(Appointment.date.desc(), Appointment.time.desc(), Appointment.id.asc())
        .limit(1)
    ).first()

    if not latest_slot:
        return None

    slot_apps = db.session.scalars(
        db.select(Appointment)
        .where(
            Appointment.patient_id == patient.id,
            Appointment.date == latest_slot.date,
            Appointment.time == latest_slot.time,
            Appointment.doctor_id == latest_slot.doctor_id,
            Appointment.status != "DA_HUY",
        )
        .order_by(Appointment.id.asc())
    ).all()

    if not slot_apps or any(a.status != "DA_KHAM" for a in slot_apps):
        return None

    app_ids = [a.id for a in slot_apps]

    # 1. Tính tổng tiền dịch vụ của toàn bộ lần khám
    treatments = db.session.scalars(
        db.select(Treatment).where(Treatment.appointment_id.in_(app_ids))
    ).all()
    treatment_ids = [t.id for t in treatments]

    service_amount = 0.0
    if treatment_ids:
        t_details = db.session.scalars(
            db.select(TreatmentDetail).where(TreatmentDetail.treatment_id.in_(treatment_ids))
        ).all()
        for td in t_details:
            service_amount += float(td.quantity or 1) * float(td.unit_price or 0)

    if service_amount == 0:
        for a in slot_apps:
            if a.service_id:
                srv = db.session.get(ClinicService, a.service_id)
                if srv:
                    service_amount += float(srv.price or 0)

    # 2. Tính tổng tiền thuốc
    medicine_amount = 0.0
    try:
        from app.models import prescriptions as pres_mod
        Prescription = getattr(pres_mod, "Prescription", None)
        PrescriptionDetail = getattr(pres_mod, "PrescriptionDetail", None)
        Medicine = getattr(pres_mod, "Medicine", None)

        if Prescription and PrescriptionDetail:
            pres_query = db.select(Prescription.id)
            if hasattr(Prescription, "appointment_id"):
                pres_query = pres_query.where(Prescription.appointment_id.in_(app_ids))
            elif hasattr(Prescription, "treatment_id") and treatment_ids:
                pres_query = pres_query.where(Prescription.treatment_id.in_(treatment_ids))
            else:
                pres_query = None

            if pres_query is not None:
                pres_ids = db.session.scalars(pres_query).all()
                if pres_ids:
                    p_details = db.session.scalars(
                        db.select(PrescriptionDetail).where(PrescriptionDetail.prescription_id.in_(pres_ids))
                    ).all()
                    for pd in p_details:
                        qty = float(pd.quantity or 1)
                        price = getattr(pd, "unit_price", None)
                        if price is None and Medicine and getattr(pd, "medicine_id", None):
                            med = db.session.get(Medicine, pd.medicine_id)
                            price = getattr(med, "price", None) or getattr(med, "unit_price", 0)
                        medicine_amount += qty * float(price or 0)
    except Exception:
        medicine_amount = 0.0

    # 3. Tính Thuế VAT (10%) và Tổng thanh toán
    subtotal = service_amount + medicine_amount
    vat_amount = round(subtotal * 0.1)
    total_amount = subtotal + vat_amount

    return {
        "appointment_id": app_ids[0],
        "patient_name": getattr(patient, "name", None) or getattr(account, "username", ""),
        "service_amount": service_amount,
        "medicine_amount": medicine_amount,
        "vat_amount": vat_amount,
        "total_amount": total_amount,
    }