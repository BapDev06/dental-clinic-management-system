"""app/dao.py — Truy vấn tài khoản, đăng ký bệnh nhân và quản lý lịch khám bằng SQLAlchemy."""

from datetime import datetime
from decimal import Decimal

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
from .models.invoices import Invoice
from .models.prescriptions import Medication, Prescription, PrescriptionDetail
from .models.treatments import Treatment, TreatmentDetail
from .services import clinic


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


class AppointmentCallError(ValueError):
    """Lịch chưa đủ điều kiện để bác sĩ gọi khám."""


def _call_block_reason(appointment, today):
    # Dùng cùng một quy tắc khi hiển thị nút và khi xử lý yêu cầu gọi khám.
    if appointment.status != "CHO_KHAM":
        return "Lịch này không còn ở trạng thái chờ khám."
    if appointment.date > today:
        return "Chưa đến ngày khám."
    if appointment.date < today:
        return "Đã quá ngày khám."
    # Tạm cho gọi trực tiếp lịch chờ khám đúng ngày đến khi có luồng tiếp nhận của thu ngân.
    return None


def _doctor_visit_summary(rows):
    # Mỗi dòng là một dịch vụ đăng ký của cùng mã lịch.
    visit = dict(rows[0])
    visit["service_name"] = ", ".join(row.service_name for row in rows if row.service_name)
    return visit


def load_doctor_queue(doctor_id):
    """Mỗi mã lịch xuất hiện một lần, kể cả khi có nhiều dịch vụ."""
    query = (
        _doctor_appointment_query(doctor_id)
        .where(Appointment.status.in_(DOCTOR_QUEUE_STATES))
        .order_by(Appointment.date, Appointment.time, db.func.length(Appointment.id),
                  Appointment.id, AppointmentService.service_id)
    )
    groups = {}
    for row in db.session.execute(query).mappings():
        # Gom các dịch vụ có cùng mã lịch maLK
        groups.setdefault(row.code, []).append(row)

    today = clinic.clinic_date()
    waiting, in_progress = [], []
    for rows in groups.values():
        visit = _doctor_visit_summary(rows)
        if visit["status"] == "DANG_KHAM":
            in_progress.append(visit)
        else:
            visit["call_block_reason"] = _call_block_reason(rows[0], today)
            waiting.append(visit)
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
    # Chỉ lấy dịch vụ của mã lịch trên URL và bác sĩ được phân công.
    query = (
        _doctor_appointment_query(doctor_id)
        .where(Appointment.id == appointment_id)
        .order_by(AppointmentService.service_id)
    )
    rows = db.session.execute(query).mappings().all()
    return _doctor_visit_summary(rows) if rows else None


def lock_doctor_visit(doctor_id, appointment_id):
    """Khóa đúng lịch của bác sĩ trước khi gọi khám, lưu điều trị hoặc kê thuốc."""
    query = (
        db.select(Appointment)
        .join(AppointmentDoctor, AppointmentDoctor.appointment_id == Appointment.id)
        .where(Appointment.id == appointment_id, AppointmentDoctor.doctor_id == doctor_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    return db.session.scalar(query)


def start_appointment(doctor_id, appointment_id):
    appointment = lock_doctor_visit(doctor_id, appointment_id)
    if appointment is None:
        return None

    # Kiểm tra lại sau khi khóa vì ngày hoặc trạng thái có thể đã thay đổi.
    reason = _call_block_reason(appointment, clinic.clinic_date())
    if reason:
        raise AppointmentCallError(reason)

    # Các lịch khác vẫn giữ nguyên trạng thái, kể cả khi trùng giờ.
    appointment.status = "DANG_KHAM"
    db.session.commit()
    return "DANG_KHAM"


def load_clinic_services(service_ids=None):
    query = db.select(ClinicService).order_by(ClinicService.name, ClinicService.id)
    if service_ids is not None:
        query = query.where(ClinicService.id.in_(service_ids))
    return db.session.scalars(query).all()


# Tìm kiếm phiếu điều trị theo mã lịch. Nếu for_update=True, sẽ khóa bản ghi để tránh hai yêu cầu cùng lúc tạo phiếu.
def load_appointment_treatment(appointment_id, *, for_update=False):
    # Mỗi mã lịch chỉ được có một phiếu, dù người phụ trách đã thay đổi.
    query = db.select(Treatment).where(Treatment.appointment_id == appointment_id)
    if for_update:
        query = query.with_for_update()
    return db.session.scalar(query)


def load_doctor_treatment(doctor_id, appointment_id, *, for_update=False):
    treatment = load_appointment_treatment(appointment_id, for_update=for_update)
    if treatment and treatment.doctor_id == doctor_id:
        return treatment
    return None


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
    # Lấy mốc thời gian của chính lịch đang xem, kể cả khi mở lại phiếu cũ.
    current = db.session.get(Appointment, current_appointment_id)
    if current is None or current.patient_id != patient_id:
        return []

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
            Appointment.status == "DA_KHAM",
            # Chỉ lấy ngày trước hoặc cùng ngày nhưng giờ khám sớm hơn.
            db.or_(
                Appointment.date < current.date,
                db.and_(Appointment.date == current.date, Appointment.time < current.time),
            ),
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


# Truy vấn trạng thái thanh toán theo mã phiếu điều trị.
def load_invoice_payment_status(treatment_id, *, for_update=False):
    """Trả về None nếu phiếu điều trị này chưa có hóa đơn."""
    query = db.select(Invoice.payment_status).where(Invoice.treatment_id == treatment_id)
    if for_update:
        query = query.with_for_update()
    return db.session.scalar(query)


def load_prescription(treatment_id, *, for_update=False):
    query = db.select(Prescription).where(Prescription.treatment_id == treatment_id)
    if for_update:
        query = query.with_for_update()
    return db.session.scalar(query)


def load_prescription_details(prescription_id):
    return db.session.execute(
        db.select(
            #NN - HIEN DON VI THUOC
            Medication.unit.label("unit"),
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


# NN

def get_invoice_by_treatment(treatment_id):
    # Mỗi phiếu điều trị có tối đa một hóa đơn.
    return Invoice.query.filter_by(treatment_id=treatment_id).first()


def load_cashier_visit(ma_lich):
    # Tìm lịch khám theo khóa chính. Ví dụ: ma_lich = "LK104".
    lich = db.session.get(Appointment, ma_lich)

    # Không tìm thấy lịch thì dừng tại đây.
    if lich is None:
        return None

    # Trong lịch có mã bệnh nhân. Dùng mã đó để lấy họ tên bệnh nhân.
    benh_nhan = db.session.get(Patient, lich.patient_id)

    # Dùng lại hàm nhóm đã viết để tìm phiếu điều trị của lịch này.
    phieu = load_appointment_treatment(lich.id)

    # Một lịch mới đặt có thể chưa có bác sĩ khám, dịch vụ thực hiện hoặc thuốc.
    bac_si = None
    dich_vu = []
    don_thuoc = None
    hoa_don = None
    thuoc = []

    if phieu is not None:
        # Họ tên bác sĩ nằm trong bảng nhân viên.
        bac_si = db.session.get(Employee, phieu.doctor_id)
        hoa_don = get_invoice_by_treatment(phieu.id)

        # Hai hàm này nhận mã phiếu điều trị, ví dụ "DT01".
        dich_vu = load_treatment_details(phieu.id)
        don_thuoc = load_prescription(phieu.id)

        if don_thuoc is not None:
            # Muốn lấy từng thuốc, phải truyền mã đơn thuốc, ví dụ "KT01".
            thuoc = load_prescription_details(don_thuoc.id)

    # Gom kết quả vào một dictionary để giao diện nhận qua một biến.
    return {
        "lich": lich,
        "benh_nhan": benh_nhan,
        "phieu": phieu,
        "bac_si": bac_si,
        "dich_vu": dich_vu,
        "don_thuoc": don_thuoc,
        "thuoc": thuoc,
        "hoa_don": hoa_don
    }


def create_cashier_invoice(ma_lich, ma_thu_ngan):
    # Khóa lịch trong lúc lập phiếu để hai thu ngân không cùng lập một hóa đơn.
    lich = Appointment.query.filter_by(id=ma_lich).with_for_update().first()

    if lich is None:
        raise ValueError("Không tìm thấy lịch khám.")

    if lich.status != "DA_KHAM":
        raise ValueError("Chỉ được lập hóa đơn khi bệnh nhân đã khám xong.")

    phieu = load_appointment_treatment(ma_lich, for_update=True)
    if phieu is None:
        raise ValueError("Lịch khám chưa có phiếu điều trị.")

    hoa_don = Invoice.query.filter_by(treatment_id=phieu.id).with_for_update().first()
    if hoa_don is not None:
        raise ValueError("Lần khám này đã có hóa đơn.")

    # Tiền dịch vụ = tổng của (số lượng thực hiện × đơn giá trên phiếu).
    tien_dich_vu = Decimal("0")
    for dv in load_treatment_details(phieu.id):
        tien_dich_vu += dv.quantity * dv.unit_price

    # Có lần khám không kê thuốc, nên tiền thuốc ban đầu bằng 0.
    tien_thuoc = Decimal("0")
    don_thuoc = load_prescription(phieu.id)

    if don_thuoc is not None:
        for thuoc in load_prescription_details(don_thuoc.id):
            tien_thuoc += thuoc.quantity * thuoc.unit_price

    # Dùng mức 10% theo dữ liệu mẫu của bài nha khoa.
    vat = ((tien_dich_vu + tien_thuoc) * Decimal("0.10")).quantize(Decimal("0.01"))

    # Dùng hàm cấp mã có sẵn của nhóm. "HD" là tiền tố của mã hóa đơn.
    hoa_don = insert_numbered_form(
        Invoice, "HD",
        treatment_id=phieu.id,
        issued_on=datetime.now().date(),
        cashier_id=ma_thu_ngan,
        service_total=tien_dich_vu,
        medicine_total=tien_thuoc,
        vat=vat,
        payment_status="ChuaThanhToan"
    )

    if hoa_don is None:
        raise ValueError("Không cấp được mã hóa đơn mới.")

    ma_hoa_don = hoa_don.id
    db.session.commit()
    return ma_hoa_don


def confirm_cashier_payment(ma_lich, ma_thu_ngan, phuong_thuc, tien_khach_dua):
    phieu = load_appointment_treatment(ma_lich)

    if phieu is None:
        raise ValueError("Không tìm thấy phiếu điều trị.")

    # Tìm hóa đơn theo lần khám đang mở và khóa nó trong lúc xác nhận.
    hoa_don = Invoice.query.filter_by(treatment_id=phieu.id).with_for_update().first()

    if hoa_don is None:
        raise ValueError("Cần lập hóa đơn trước khi thanh toán.")

    if hoa_don.payment_status == "DaThanhToan":
        raise ValueError("Hóa đơn này đã được thanh toán.")

    tien_thoi = None

    if phuong_thuc == "TienMat":
        # Ô tiền khách đưa nhận số nguyên đồng. Ví dụ nhập 573000.
        if not tien_khach_dua.isascii() or not tien_khach_dua.isdigit():
            raise ValueError("Vui lòng nhập tiền khách đưa bằng chữ số.")

        tien_thoi = Decimal(tien_khach_dua) - hoa_don.total
        if tien_thoi < 0:
            raise ValueError("Số tiền khách đưa chưa đủ.")

    elif phuong_thuc != "ChuyenKhoan":
        raise ValueError("Phương thức thanh toán không hợp lệ.")

    # Chỉ cập nhật sau khi đã kiểm tra đủ điều kiện.
    hoa_don.payment_method = phuong_thuc
    hoa_don.payment_status = "DaThanhToan"
    hoa_don.paid_at = datetime.now()
    hoa_don.cashier_id = ma_thu_ngan

    db.session.commit()
    return tien_thoi


def load_unpaid_invoices():
    # Mỗi dòng lấy 4 thông tin để hiển thị trong bảng của thu ngân.
    return (
        db.session.query(
            Appointment.id.label("ma_lich"),
            Invoice.id.label("ma_hoa_don"),
            Patient.name.label("ho_ten"),
            Invoice.total.label("tong_tien")
        )
        .select_from(Invoice)
        .join(Treatment, Invoice.treatment_id == Treatment.id)
        .join(Appointment, Treatment.appointment_id == Appointment.id)
        .join(Patient, Appointment.patient_id == Patient.id)
        .filter(Invoice.payment_status == "ChuaThanhToan")
        .order_by(Invoice.issued_on.desc(), Invoice.id.desc())
        .all()
    )


def load_revenue_invoices(tu_ngay, den_ngay, ma_bac_si):
    # Mỗi kết quả là một hóa đơn đã thanh toán.
    query = (
        db.session.query(
            Invoice.paid_at.label("ngay_thu"),
            Invoice.total.label("so_tien"),
            Appointment.patient_id.label("ma_benh_nhan")
        )
        .select_from(Invoice)
        .join(Treatment, Invoice.treatment_id == Treatment.id)
        .join(Appointment, Treatment.appointment_id == Appointment.id)
        .filter(
            Invoice.payment_status == "DaThanhToan",
            Invoice.paid_at >= tu_ngay,
            Invoice.paid_at < den_ngay
        )
    )

    # Để trống nghĩa là quản lý chọn "Tất cả bác sĩ".
    if ma_bac_si:
        query = query.filter(Treatment.doctor_id == ma_bac_si)

    return query.order_by(Invoice.paid_at).all()


# tiep nhan, quan li lich cua thu ngan
def load_reception_appointments():
    # Lấy lịch khám, đưa ngày gần đây lên trước.
    # Các lịch cùng ngày được xếp từ giờ sớm đến giờ muộn.
    return (
        Appointment.query
        .order_by(Appointment.date.desc(), Appointment.time, Appointment.id)
        .all()
    )


def update_reception_status(ma_lich, thao_tac, ma_thu_ngan):
    hom_nay = clinic.clinic_date()

    # Bắt đầu từ đúng mã lịch thu ngân vừa bấm.
    query = Appointment.query.filter_by(id=ma_lich)

    if thao_tac == "duyet":
        # Được duyệt lịch hôm nay và tương lai.
        query = query.filter(
            Appointment.status == "CHO_XAC_NHAN",
            Appointment.date >= hom_nay
        )
        trang_thai_moi = "DA_XAC_NHAN"
        thong_bao_loi = "Chỉ được duyệt lịch còn chờ xác nhận và chưa quá ngày hẹn."

    elif thao_tac == "tiep_nhan":
        # Chỉ so sánh NGÀY. Khách đến sớm hơn giờ hẹn vẫn tiếp nhận được.
        query = query.filter(
            Appointment.status == "DA_XAC_NHAN",
            Appointment.date == hom_nay
        )
        trang_thai_moi = "CHO_KHAM"
        thong_bao_loi = "Chỉ được tiếp nhận lịch đã xác nhận trong đúng ngày hẹn."

    else:
        raise ValueError("Thao tác không hợp lệ.")

    so_dong = query.update({
        Appointment.status: trang_thai_moi,
        Appointment.cashier_id: ma_thu_ngan
    }, synchronize_session=False)

    if so_dong == 0:
        raise ValueError(thong_bao_loi)

    db.session.commit()
