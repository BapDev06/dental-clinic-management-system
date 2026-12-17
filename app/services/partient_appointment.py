from datetime import datetime, time as dt_time
from sqlalchemy import Time
from app import db, dao
from app.models.appointments import Appointment, Patient
from app.services import partient_notification as notification_service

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
    """Ghi đè thông tin đăng ký khám gần nhất vào hồ sơ bệnh nhân"""
    if hasattr(patient, "name"):
        patient.name = fullname

    for phone_attr in ("phone", "phone_number"):
        if hasattr(patient, phone_attr):
            setattr(patient, phone_attr, phone or None)

    if hasattr(patient, "address"):
        patient.address = address or None

    if hasattr(patient, "email"):
        patient.email = email or None

    parsed_dob = datetime.strptime(dob, "%Y-%m-%d").date() if dob else None
    for dob_attr in ("birth_date", "dob"):
        if hasattr(patient, dob_attr):
            setattr(patient, dob_attr, parsed_dob)

    if hasattr(patient, "gender"):
        patient.gender = _normalize_gender(gender) if gender else None


def _get_service_names_text(service_ids):
    """Lấy danh sách tên dịch vụ nối bằng dấu phẩy để đưa vào thông báo"""
    ClinicService = getattr(dao, "ClinicService", None)
    if not ClinicService or not service_ids:
        return ", ".join(str(sid) for sid in service_ids)
    services = db.session.scalars(
        db.select(ClinicService).where(ClinicService.id.in_(service_ids))
    ).all()
    service_map = {str(s.id): s.name for s in services}
    ordered_names = [service_map.get(str(sid), str(sid)) for sid in service_ids]
    return ", ".join(ordered_names)


def _format_notify_suffix(notify_result):
    """Tạo đoạn ghi chú ngắn về kênh thông báo đã gửi thành công"""
    sent_channels = []
    if notify_result.get("email", (False, ""))[0]:
        sent_channels.append("email")
    if notify_result.get("sms", (False, ""))[0]:
        sent_channels.append("SMS")
    if not sent_channels:
        return ""
    return f" (Đã gửi thông báo qua {' & '.join(sent_channels)}.)"


def get_doctor_day_status(doctor_id, appointment_date):
    """Đếm tổng số lịch khám trong ngày và danh sách khung giờ đã đặt của 1 bác sĩ"""
    target_date = datetime.strptime(appointment_date, "%Y-%m-%d").date()

    apps = db.session.scalars(
        db.select(Appointment).where(
            Appointment.doctor_id == doctor_id,
            Appointment.date == target_date,
            Appointment.status != "DA_HUY",
        )
    ).all()

    booked_slots = sorted({_format_time(a.time) for a in apps if a.time})
    return len(apps), booked_slots


def create_appointment(account, fullname, phone, address, email, dob, gender,
                       service_ids, doctor_id, appointment_date, time_slot, save_info=False):
    if not service_ids:
        return False, "Vui lòng chọn ít nhất một dịch vụ!"

    target_date = datetime.strptime(appointment_date, "%Y-%m-%d").date()
    if target_date < datetime.now().date():
        return False, "Ngày khám không được nhỏ hơn ngày hiện tại!"

    if time_slot not in ALL_TIME_SLOTS:
        return False, "Khung giờ khám không hợp lệ!"

    num_services = len(service_ids)
    db_time = _to_db_time(time_slot)
    date_display = target_date.strftime("%d/%m/%Y")

    # Lấy hoặc tạo mới hồ sơ Patient gắn với tài khoản nếu chưa có
    patient = dao.get_patient_by_account(account)
    if not patient:
        next_bn = _get_next_seq_number(Patient, "BN")
        patient_id = f"BN{next_bn:02d}"
        patient = Patient(id=patient_id, name=fullname)
        if hasattr(patient, "account_id"):
            patient.account_id = account.id
        db.session.add(patient)
        db.session.flush()
        if hasattr(account, "patient_id"):
            account.patient_id = patient_id

    # Kiểm tra bệnh nhân có bị trùng giờ khám của chính mình trong ngày không
    patient_conflict = db.session.scalar(
        db.select(Appointment).where(
            Appointment.patient_id == patient.id,
            Appointment.date == target_date,
            Appointment.time == db_time,
            Appointment.status != "DA_HUY",
        )
    )
    if patient_conflict:
        return False, f"Bạn đã có lịch khám vào khung giờ {time_slot} ngày {date_display}!"

    chosen_doctor_id = None

    # 1. Bệnh nhân chọn bác sĩ cụ thể
    if doctor_id:
        chosen_doctor_id = doctor_id
        doctor_name = dao.load_doctor_name(chosen_doctor_id) or "Bác sĩ"
        total_today, booked_slots = get_doctor_day_status(chosen_doctor_id, appointment_date)

        if total_today >= MAX_APPOINTMENTS_PER_DAY:
            return False, f"{doctor_name} đã nhận đủ tối đa {MAX_APPOINTMENTS_PER_DAY} lịch khám trong ngày {date_display}, vui lòng chọn ngày hoặc bác sĩ khác!"

        if total_today + num_services > MAX_APPOINTMENTS_PER_DAY:
            remain = MAX_APPOINTMENTS_PER_DAY - total_today
            return False, f"{doctor_name} chỉ còn nhận tối đa {remain} lịch nữa trong ngày {date_display} (bạn đang chọn {num_services} dịch vụ)!"

        if time_slot in booked_slots:
            return False, f"Khung giờ {time_slot} ngày {date_display} của {doctor_name} đã có người đặt, vui lòng chọn khung giờ khác!"

    # 2. Bệnh nhân không chọn bác sĩ -> tự phân bổ bác sĩ còn trống giờ và chưa vượt quá 5 lịch/ngày
    else:
        for doc in dao.load_doctors_with_name():
            total_today, booked_slots = get_doctor_day_status(doc["id"], appointment_date)
            if total_today + num_services <= MAX_APPOINTMENTS_PER_DAY and time_slot not in booked_slots:
                chosen_doctor_id = doc["id"]
                break

        if not chosen_doctor_id:
            return False, f"Tất cả bác sĩ đều đã kín khung giờ {time_slot} hoặc đủ {MAX_APPOINTMENTS_PER_DAY} lịch trong ngày {date_display}!"

    doctor_name = dao.load_doctor_name(chosen_doctor_id) or "Bác sĩ"

    # 3. Nếu bệnh nhân tick "Lưu thông tin" -> cập nhật đè thông tin gần nhất vào hồ sơ
    if save_info:
        _save_latest_patient_info(patient, fullname, phone, address, email, dob, gender)

    # 4. Lưu đủ các dịch vụ vào cùng ngày/giờ/bác sĩ (dùng chung 1 mã lịch đại diện)
    next_lk = _get_next_seq_number(Appointment, "LK")
    master_lk_id = f"LK{next_lk:02d}"
    for idx, srv_id in enumerate(service_ids):
        new_app = Appointment(
            id=f"LK{next_lk + idx:02d}",
            patient_id=patient.id,
            doctor_id=chosen_doctor_id,
            service_id=srv_id,
            date=target_date,
            time=db_time,
            status="CHO_KHAM",
        )
        db.session.add(new_app)

    db.session.commit()

    # 5. Gửi thông báo qua SendGrid (Email) & Twilio (SMS) sau khi đã lưu CSDL thành công
    target_email = (email or "").strip() or getattr(patient, "email", None)
    target_phone = (phone or "").strip() or getattr(patient, "phone", None) or getattr(patient, "phone_number", None)
    service_names_text = _get_service_names_text(service_ids)
    notify_result = notification_service.send_appointment_confirmation(
        to_email=target_email,
        to_phone=target_phone,
        patient_name=fullname or getattr(patient, "name", ""),
        appointment_id=master_lk_id,
        doctor_name=doctor_name,
        service_names=service_names_text,
        appointment_date_str=date_display,
        time_slot=time_slot,
    )

    return True, f"Đặt lịch khám thành công! Mã lịch của bạn là {master_lk_id}.{_format_notify_suffix(notify_result)}"


def cancel_appointment(appointment_id, account):
    """Hủy toàn bộ lịch hẹn có cùng mã lịch đại diện khi đang Chờ khám"""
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

    if app_obj.status not in ("CHO_KHAM", "CHO_XAC_NHAN"):
        return False, "Chỉ có thể hủy lịch hẹn đang ở trạng thái Chờ khám!"

    same_booking_apps = db.session.scalars(
        db.select(Appointment).where(
            Appointment.patient_id == patient.id,
            Appointment.date == app_obj.date,
            Appointment.time == app_obj.time,
            Appointment.doctor_id == app_obj.doctor_id,
            Appointment.status.in_(("CHO_KHAM", "CHO_XAC_NHAN")),
        )
    ).all()

    service_ids = [item.service_id for item in same_booking_apps if item.service_id]
    doctor_name = dao.load_doctor_name(app_obj.doctor_id) or "Bác sĩ"
    date_display = app_obj.date.strftime("%d/%m/%Y") if hasattr(app_obj.date, "strftime") else str(app_obj.date)
    time_display = _format_time(app_obj.time)

    for item in same_booking_apps:
        item.status = "DA_HUY"

    db.session.commit()

    # Gửi thông báo hủy lịch qua SendGrid & Twilio
    target_email = getattr(patient, "email", None)
    target_phone = getattr(patient, "phone", None) or getattr(patient, "phone_number", None)
    service_names_text = _get_service_names_text(service_ids)
    notify_result = notification_service.send_appointment_cancellation(
        to_email=target_email,
        to_phone=target_phone,
        patient_name=getattr(patient, "name", ""),
        appointment_id=appointment_id,
        doctor_name=doctor_name,
        service_names=service_names_text,
        appointment_date_str=date_display,
        time_slot=time_display,
    )

    return True, f"Đã hủy lịch hẹn {appointment_id}.{_format_notify_suffix(notify_result)}"