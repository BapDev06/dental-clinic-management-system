# ThanhTuan
from datetime import datetime, time as dt_time, timezone, timedelta

from sqlalchemy import Time
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app import db, dao
from app.models.appointments import (
    Appointment,
    AppointmentDoctor,
    AppointmentService,
    Doctor,
    Patient,
)

MAX_APPOINTMENTS_PER_DAY = 5
ALL_TIME_SLOTS = ['07:00', '08:00', '09:00', '10:00', '11:00', '13:00', '14:00', '15:00', '16:00', '17:00']


def _get_column(model, attr_name):
    """Lấy đối tượng Column thực tế từ thuộc tính ORM"""
    attr = getattr(model, attr_name, None)
    if attr is not None and hasattr(attr, "property") and hasattr(attr.property, "columns"):
        return attr.property.columns[0]
    if attr_name in model.__table__.columns:
        return model.__table__.columns[attr_name]
    return None


def _format_time(t):
    if not t:
        return ""
    return t.strftime("%H:%M") if hasattr(t, "strftime") else str(t)[:5]


def _to_db_time(slot_str):
    col = _get_column(Appointment, "time")
    if col is not None and isinstance(col.type, Time):
        hour, minute = map(int, slot_str.split(":"))
        return dt_time(hour, minute)
    return slot_str


def _normalize_gender(gender_val):
    if not gender_val:
        return gender_val
    col = _get_column(Patient, "gender")
    if col is not None:
        enums = getattr(col.type, "enums", None)
        if enums:
            if gender_val == "Nam" and "NAM" in enums:
                return "NAM"
            if gender_val == "Nữ" and "NU" in enums:
                return "NU"
    return gender_val


def _get_next_seq_number(model, prefix):
    """Lấy số thứ tự tiếp theo dựa trên các mã dạng prefix + số (VD: LK139 -> 140)"""
    existing_ids = db.session.scalars(
        db.select(model.id).where(model.id.like(f"{prefix}%"))
    ).all()

    max_num = 0
    for item_id in existing_ids:
        if item_id and item_id.startswith(prefix):
            suffix = item_id[len(prefix):]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
    return max_num + 1


def _save_latest_patient_info(patient, fullname, phone, address, email, dob, gender):
    """Cập nhật thông tin mới nhất vào hồ sơ bệnh nhân."""
    if hasattr(patient, "name") and fullname:
        patient.name = fullname

    # Các cột này đã được khai báo trong Patient. Lưu cùng giao dịch với lịch khám.
    patient.phone = phone or None
    patient.address = address or None
    patient.email = email or None

    parsed_dob = None
    if dob:
        try:
            parsed_dob = datetime.strptime(dob.strip(), "%Y-%m-%d").date()
        except ValueError:
            parsed_dob = None

    for dob_attr in ("birth_date", "dob"):
        if hasattr(patient, dob_attr):
            setattr(patient, dob_attr, parsed_dob)

    if hasattr(patient, "gender"):
        patient.gender = _normalize_gender(gender) if gender else None


def get_doctor_day_status(doctor_id, appointment_date):
    """Đếm tổng số lịch khám trong ngày và danh sách khung giờ đã đặt của 1 bác sĩ"""
    target_date = datetime.strptime(appointment_date, "%Y-%m-%d").date()

    apps = db.session.scalars(
        db.select(Appointment)
        .join(AppointmentDoctor, AppointmentDoctor.appointment_id == Appointment.id)
        .where(
            AppointmentDoctor.doctor_id == doctor_id,
            Appointment.date == target_date,
            Appointment.status != "DA_HUY",
        )
    ).all()

    booked_slots = sorted({_format_time(a.time) for a in apps if a.time})
    return len(apps), booked_slots


def _lock_doctor_and_day_slots(doctor_id, target_date):
    """Khóa dòng bác sĩ (FOR UPDATE) rồi đọc lại số lịch & khung giờ đã đặt trong ngày."""
    doctor = db.session.scalar(
        db.select(Doctor)
        .where(Doctor.id == doctor_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if not doctor:
        return None, 0, set()

    times = db.session.scalars(
        db.select(Appointment.time)
        .join(AppointmentDoctor, AppointmentDoctor.appointment_id == Appointment.id)
        .where(
            AppointmentDoctor.doctor_id == doctor_id,
            Appointment.date == target_date,
            Appointment.status != "DA_HUY",
        )
        .with_for_update()
    ).all()

    booked_slots = {_format_time(t) for t in times if t}
    return doctor, len(times), booked_slots


def create_appointment(account, fullname, phone, address,
                       email, dob, gender, service_ids,
                       doctor_id, appointment_date, time_slot,
                       save_info=False, cashier_id=None,
                       counter_patient_id=None):
    # Kiểm tra độ dài trước khi ghi để MySQL không cắt mất thông tin liên hệ.
    if save_info and len(email) > Patient.email.type.length:
        return False, f"Email không được vượt quá {Patient.email.type.length} ký tự."
    if save_info and len(address) > Patient.address.type.length:
        return False, f"Địa chỉ không được vượt quá {Patient.address.type.length} ký tự."
    if not service_ids:
        return False, "Vui lòng chọn ít nhất một dịch vụ!"

    try:
        target_date = datetime.strptime(appointment_date, "%Y-%m-%d").date()
    except ValueError:
        return False, "Ngày khám không hợp lệ!"

    if time_slot not in ALL_TIME_SLOTS:
        return False, "Khung giờ khám không hợp lệ!"

    now = datetime.now(
        timezone(timedelta(hours=7))
    ).replace(tzinfo=None)
    chosen_dt = datetime.strptime(f"{appointment_date} {time_slot}", "%Y-%m-%d %H:%M")

    if target_date < now.date():
        return False, "Ngày khám không được nhỏ hơn ngày hiện tại!"

    if chosen_dt <= now:
        return False, "Giờ khám đã qua, vui lòng chọn khung giờ khác!"

    unique_service_ids = list(dict.fromkeys(service_ids))
    db_time = _to_db_time(time_slot)
    date_display = target_date.strftime("%d/%m/%Y")

    for attempt in range(3):
        try:
            # NN - Phân biệt đặt tại quầy và đặt trực tuyến
            if cashier_id:
                patient = (
                    db.session.get(Patient, counter_patient_id)
                    if counter_patient_id else None
                )

                if counter_patient_id and not patient:
                    db.session.rollback()
                    return False, "Không tìm thấy bệnh nhân."

            else:
                patient = dao.get_patient_by_account(account)
            if not patient:
                next_bn = _get_next_seq_number(Patient, "BN")
                patient_id = f"BN{next_bn:02d}"
                patient = Patient(id=patient_id, name=fullname)
                if not cashier_id and hasattr(patient, "account_id"):
                    patient.account_id = account.id
                db.session.add(patient)
                db.session.flush()
                if not cashier_id and hasattr(account, "patient_id"):
                    account.patient_id = patient_id
            else:
                db.session.execute(
                    db.select(Patient.id)
                    .where(Patient.id == patient.id)
                    .with_for_update()
                )

            patient_conflict = db.session.scalar(
                db.select(Appointment.id).where(
                    Appointment.patient_id == patient.id,
                    Appointment.date == target_date,
                    Appointment.time == db_time,
                    Appointment.status != "DA_HUY",
                )
            )
            if patient_conflict:
                db.session.rollback()
                return False, f"Bạn đã có lịch khám vào khung giờ {time_slot} ngày {date_display}!"

            chosen_doctor_id = None

            if doctor_id:
                chosen_doctor_id = doctor_id
                doctor_name = dao.load_doctor_name(chosen_doctor_id) or "Bác sĩ"
                doctor, total_today, booked_slots = _lock_doctor_and_day_slots(chosen_doctor_id, target_date)
                if not doctor:
                    db.session.rollback()
                    return False, "Không tìm thấy bác sĩ được chọn!"

                if total_today >= MAX_APPOINTMENTS_PER_DAY:
                    db.session.rollback()
                    return False, (
                        f"{doctor_name} đã nhận đủ tối đa {MAX_APPOINTMENTS_PER_DAY} "
                        f"lịch khám trong ngày {date_display}, vui lòng chọn ngày hoặc bác sĩ khác!"
                    )

                if time_slot in booked_slots:
                    db.session.rollback()
                    return False, (
                        f"Khung giờ {time_slot} ngày {date_display} của {doctor_name} "
                        f"đã có người đặt, vui lòng chọn khung giờ khác!"
                    )
            else:
                doctor_ids = sorted(doc["id"] for doc in dao.load_doctors_with_name())
                for doc_id in doctor_ids:
                    doctor, total_today, booked_slots = _lock_doctor_and_day_slots(doc_id, target_date)
                    if doctor and total_today < MAX_APPOINTMENTS_PER_DAY and time_slot not in booked_slots:
                        chosen_doctor_id = doc_id
                        break

                if not chosen_doctor_id:
                    db.session.rollback()
                    return False, (
                        f"Tất cả bác sĩ đều đã kín khung giờ {time_slot} hoặc đủ "
                        f"{MAX_APPOINTMENTS_PER_DAY} lịch trong ngày {date_display}!"
                    )

            if save_info:
                _save_latest_patient_info(patient, fullname, phone, address, email, dob, gender)
                db.session.add(patient)

            next_lk = _get_next_seq_number(Appointment, "LK")
            new_lk_id = f"LK{next_lk:02d}"

            new_app = Appointment(
                id=new_lk_id,
                patient_id=patient.id,
                date=target_date,
                time=db_time,

                # Đặt tại quầy được xác nhận ngay
                status="DA_XAC_NHAN" if cashier_id else "CHO_XAC_NHAN",

                # Ghi nhận nhân viên đặt lịch
                cashier_id=cashier_id,
            )
            db.session.add(new_app)
            db.session.flush()

            for srv_id in unique_service_ids:
                db.session.add(
                    AppointmentService(
                        appointment_id=new_lk_id,
                        service_id=srv_id,
                    )
                )

            db.session.add(
                AppointmentDoctor(
                    appointment_id=new_lk_id,
                    doctor_id=chosen_doctor_id,
                )
            )

            db.session.commit()
            return True, f"Đặt lịch khám thành công! Mã lịch của bạn là {new_lk_id}."

        except IntegrityError as exc:
            db.session.rollback()
            orig_code = getattr(getattr(exc, "orig", None), "args", [None])[0]
            # Chỉ retry khi trùng khóa chính/mã LK (MySQL 1062); các lỗi ràng buộc khác báo về ngay.
            if orig_code == 1062 and attempt < 2:
                continue
            return False, "Khung giờ hoặc mã lịch vừa được cập nhật bởi thao tác khác. Vui lòng thử lại."
        except SQLAlchemyError:
            db.session.rollback()
            return False, "Chưa thể lưu lịch khám do lỗi hệ thống. Vui lòng thử lại."

    return False, "Chưa thể lưu lịch khám do lỗi hệ thống. Vui lòng thử lại."


def cancel_appointment(appointment_id, account):
    """Chỉ cho hủy lịch hẹn khi đang ở trạng thái Chờ xác nhận (CHO_XAC_NHAN)"""
    patient = dao.get_patient_by_account(account)
    if not patient:
        return False, "Không tìm thấy hồ sơ bệnh nhân!"

    app_obj = db.session.scalar(
        db.select(Appointment).where(
            Appointment.id == appointment_id,
            Appointment.patient_id == patient.id,
        )
    )

    if not app_obj:
        return False, "Không tìm thấy lịch hẹn!"

    if app_obj.status != "CHO_XAC_NHAN":
        return False, "Chỉ có thể hủy lịch hẹn đang ở trạng thái Chờ xác nhận!"

    try:
        app_obj.status = "DA_HUY"
        db.session.commit()
        return True, f"Đã hủy lịch hẹn {appointment_id}."
    except SQLAlchemyError:
        db.session.rollback()
        return False, "Chưa thể hủy lịch hẹn do lỗi hệ thống. Vui lòng thử lại."
