"""app/dao.py — Truy vấn tài khoản, đăng ký bệnh nhân và quản lý lịch khám bằng SQLAlchemy."""

from sqlalchemy.exc import IntegrityError, OperationalError
from werkzeug.security import check_password_hash, generate_password_hash

from . import db
from .models.account import Account
from .models.appointments import (
    Appointment,
    AppointmentDoctor,
    AppointmentService,
    ClinicService,
    Doctor,
    Employee,
    Patient,
)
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
            # dùng check_password_hash() để kiểm tra mật khẩu người dùng gõ với bản băm trong MySQL. Nếu đúng, trả về đối tượng Account; nếu sai, trả về None.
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

# Băm mật khẩu trước khi lưu vào cơ sở dữ liệu. Nếu tên đăng nhập đã tồn tại, sẽ ném ra lỗi IntegrityError.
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
        .join(Patient, Appointment.patient_id == Patient.id)
        .join(AppointmentDoctor, AppointmentDoctor.appointment_id == Appointment.id)
        .outerjoin(AppointmentService, AppointmentService.appointment_id == Appointment.id)
        .outerjoin(ClinicService, AppointmentService.service_id == ClinicService.id)
        .where(AppointmentDoctor.doctor_id == doctor_id)
    )


DOCTOR_QUEUE_STATES = ("CHO_KHAM", "DANG_KHAM")


def _doctor_slot_filters(slot):
    return (
        Appointment.patient_id == slot.patient_id,
        Appointment.date == slot.date,
        Appointment.time == slot.time,
    )


def _doctor_visit_summary(rows, primary):
    visit = dict(primary)
    services = [row.service_name for row in rows if row.service_name]
    visit["service_name"] = ", ".join(dict.fromkeys(services))
    if any(row.status == "DANG_KHAM" for row in rows):
        visit["status"] = "DANG_KHAM"
    return visit


"""Gom các dòng có cùng bệnh nhân, ngày và giờ.
Hàm lấy mã nhỏ nhất làm mã đại diện và nối tên các dịch vụ để hiển thị trên một dòng."""
def load_doctor_queue(doctor_id):
    query = (
        _doctor_appointment_query(doctor_id)
        .where(Appointment.status.in_(DOCTOR_QUEUE_STATES))
        .order_by(Appointment.date, Appointment.time, db.func.length(Appointment.id), Appointment.id)
    )
    groups = {}
    for row in db.session.execute(query).mappings():
        groups.setdefault((row.patient_id, row.date, row.time), []).append(row)

    waiting, in_progress = [], []
    for rows in groups.values():
        visit = _doctor_visit_summary(rows, rows[0])
        target = in_progress if visit["status"] == "DANG_KHAM" else waiting
        target.append(visit)
    return waiting, in_progress


def load_completed_appointments(doctor_id):
    # Mỗi lịch chỉ có một phiếu. Nối thêm bảng dịch vụ ở đây sẽ lặp phiếu theo số dịch vụ.
    query = (
        db.select(
            Appointment.id.label("code"),
            Patient.name.label("patient_name"),
            Appointment.date.label("date"),
        )
        .select_from(Treatment)
        .join(Appointment, Appointment.id == Treatment.appointment_id)
        .join(Patient, Patient.id == Appointment.patient_id)
        .join(AppointmentDoctor, AppointmentDoctor.appointment_id == Appointment.id)
        # Bác sĩ phải được phân công cho lịch và là người lập phiếu.
        .where(
            Appointment.status == "DA_KHAM",
            AppointmentDoctor.doctor_id == doctor_id,
            Treatment.doctor_id == doctor_id,
        )
        .order_by(Appointment.date.desc(), Appointment.time.desc(), Appointment.id)
    )
    return db.session.execute(query).mappings().all()


def load_doctor_appointment(doctor_id, appointment_id):
    query = _doctor_appointment_query(doctor_id)
    selected = db.session.execute(query.where(Appointment.id == appointment_id)).mappings().first()
    if selected is None:
        return None
    if selected.status not in (*DOCTOR_QUEUE_STATES, "DA_KHAM"):
        return dict(selected)

    states = ("DA_KHAM",) if selected.status == "DA_KHAM" else DOCTOR_QUEUE_STATES
    slot_query = query.where(*_doctor_slot_filters(selected), Appointment.status.in_(states)).order_by(
        db.func.length(Appointment.id), Appointment.id
    )
    rows = db.session.execute(slot_query).mappings().all()
    if selected.status == "DA_KHAM":
        saved_code = _single_treated_appointment_code(doctor_id, [row.code for row in rows])
        if saved_code is None:
            return dict(selected)
        primary = next((row for row in rows if row.code == saved_code), rows[0])
    else:
        primary = rows[0]
    return _doctor_visit_summary(rows, primary)


def _single_treated_appointment_code(doctor_id, codes, *, for_update=False):
    query = db.select(Treatment.appointment_id).where(
        Treatment.appointment_id.in_(codes), Treatment.doctor_id == doctor_id
    )
    if for_update:
        query = query.with_for_update()
    saved_codes = db.session.scalars(query).all()
    return saved_codes[0] if len(saved_codes) == 1 else None


"""Khóa các dòng của cùng ca trong lúc cập nhật.
Khi bấm Gọi khám, toàn bộ ca chuyển sang DANG_KHAM cùng nhau"""
def lock_doctor_visit(doctor_id, appointment_id):
    slot = db.session.execute(
        db.select(Appointment.id, Appointment.patient_id, Appointment.date, Appointment.time)
        .join(AppointmentDoctor, AppointmentDoctor.appointment_id == Appointment.id)
        .where(Appointment.id == appointment_id, AppointmentDoctor.doctor_id == doctor_id)
    ).first()
    if slot is None:
        return None, []

    rows = db.session.scalars(
        db.select(Appointment)
        .join(AppointmentDoctor, AppointmentDoctor.appointment_id == Appointment.id)
        .where(AppointmentDoctor.doctor_id == doctor_id, *_doctor_slot_filters(slot))
        .order_by(Appointment.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).all()
    selected = next((row for row in rows if row.id == slot.id), None)
    if selected is None:
        return None, []

    completed = [row for row in rows if row.status == "DA_KHAM"]
    if selected.status == "DA_KHAM":
        saved_code = _single_treated_appointment_code(
            doctor_id, [row.id for row in completed], for_update=True
        )
        primary = next((row for row in completed if row.id == saved_code), selected)
        return primary, [primary]
    if selected.status not in DOCTOR_QUEUE_STATES:
        return selected, [selected]
    if completed:
        return selected, []

    active = [row for row in rows if row.status in DOCTOR_QUEUE_STATES]
    primary = min(active, key=lambda row: (len(row.id), row.id))
    return primary, active


def start_appointment(doctor_id, appointment_id):
    appointment, visit_rows = lock_doctor_visit(doctor_id, appointment_id)
    if appointment is None:
        return None
    if not visit_rows:
        return "VISIT_CONFLICT"
    if appointment.status not in DOCTOR_QUEUE_STATES:
        return appointment.status

    for row in visit_rows:
        row.status = "DANG_KHAM"
    db.session.commit()
    return "DANG_KHAM"


def load_clinic_services(service_ids=None):
    query = db.select(ClinicService).order_by(ClinicService.name, ClinicService.id)
    if service_ids is not None:
        query = query.where(ClinicService.id.in_(service_ids))
    return db.session.scalars(query).all()


def load_doctor_treatment(doctor_id, appointment_id, *, for_update=False):
    query = db.select(Treatment).where(
        Treatment.appointment_id == appointment_id, Treatment.doctor_id == doctor_id
    )
    if for_update:
        query = query.with_for_update()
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


def insert_numbered_form(model, prefix, **fields):
    """Cấp mã tiếp theo sau số lớn nhất của từng loại phiếu DT hoặc KT."""
    suffix = db.func.substr(model.id, len(prefix) + 1)
    highest = db.session.scalar(
        db.select(db.func.max(db.cast(suffix, db.BigInteger)))
        .where(model.id.regexp_match(f"^{prefix}[0-9]+$"))
    )
    number = (highest or 0) + 1

    while True:
        code = f"{prefix}{number:02d}"
        if len(code) > model.id.type.length:
            return None

        form = model(id=code, **fields)
        try:
            with db.session.begin_nested():
                db.session.add(form)
                db.session.flush()
        except IntegrityError:
            conflict = db.session.scalar(db.select(model.id).where(model.id == code).with_for_update())
            if conflict is None:
                raise
            number += 1
            continue
        return form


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
    """Lấy danh sách lịch hẹn của bệnh nhân, gom nhiều dịch vụ / bác sĩ của cùng 1 lịch khám thành 1 dòng"""
    patient = get_patient_by_account(account)
    if not patient:
        return []

    query = (
        db.select(
            Appointment.id.label("id"),
            Appointment.date.label("date"),
            Appointment.time.label("time"),
            Appointment.status.label("status"),
            AppointmentDoctor.doctor_id.label("doctor_id"),
            Employee.name.label("doctor_name"),
            ClinicService.name.label("service_name"),
        )
        .select_from(Appointment)
        .outerjoin(AppointmentDoctor, AppointmentDoctor.appointment_id == Appointment.id)
        .outerjoin(Doctor, AppointmentDoctor.doctor_id == Doctor.id)
        .outerjoin(Employee, Doctor.id == Employee.id)
        .outerjoin(AppointmentService, AppointmentService.appointment_id == Appointment.id)
        .outerjoin(ClinicService, AppointmentService.service_id == ClinicService.id)
        .where(Appointment.patient_id == patient.id)
        .order_by(Appointment.date.desc(), Appointment.time.desc(), Appointment.id.asc())
    )
    rows = db.session.execute(query).mappings().all()

    grouped = []
    group_map = {}
    for r in rows:
        key = r["id"]
        if key not in group_map:
            item = {
                "id": r["id"],
                "date": r["date"],
                "time": r["time"],
                "status": r["status"],
                "doctor_id": r["doctor_id"],
                "doctor_name": r["doctor_name"],
                "doctors": [r["doctor_name"]] if r["doctor_name"] else [],
                "services": [r["service_name"]] if r["service_name"] else [],
            }
            group_map[key] = item
            grouped.append(item)
        else:
            item = group_map[key]
            if r["doctor_name"] and r["doctor_name"] not in item["doctors"]:
                item["doctors"].append(r["doctor_name"])
                if not item["doctor_name"]:
                    item["doctor_name"] = r["doctor_name"]
            if r["service_name"] and r["service_name"] not in item["services"]:
                item["services"].append(r["service_name"])

    for item in grouped:
        item["doctor_name"] = ", ".join(item["doctors"]) if item["doctors"] else "-"
        item["service_name"] = ", ".join(item["services"]) if item["services"] else "-"

    return grouped


def load_latest_patient_invoice(account):
    """Chỉ trả về hóa đơn khi lịch khám gần nhất đã khám xong (DA_KHAM)"""
    patient = get_patient_by_account(account)
    if not patient:
        return None

    latest_app = db.session.scalar(
        db.select(Appointment)
        .where(
            Appointment.patient_id == patient.id,
            Appointment.status != "DA_HUY",
        )
        .order_by(Appointment.date.desc(), Appointment.time.desc(), Appointment.id.asc())
        .limit(1)
    )

    if not latest_app or latest_app.status != "DA_KHAM":
        return None

    app_ids = [latest_app.id]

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
        app_services = db.session.scalars(
            db.select(AppointmentService).where(AppointmentService.appointment_id == latest_app.id)
        ).all()
        for item in app_services:
            if item.applied_price is not None:
                service_amount += float(item.quantity or 1) * float(item.applied_price)
            else:
                srv = db.session.get(ClinicService, item.service_id)
                if srv:
                    service_amount += float(item.quantity or 1) * float(srv.price or 0)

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
        "appointment_id": latest_app.id,
        "patient_name": getattr(patient, "name", None) or getattr(account, "username", ""),
        "service_amount": service_amount,
        "medicine_amount": medicine_amount,
        "vat_amount": vat_amount,
        "total_amount": total_amount,
    }