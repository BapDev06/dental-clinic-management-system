import html
import os
import re


def _format_vn_phone(phone):
    """Chuẩn hóa số điện thoại Việt Nam sang định dạng E.164 cho Twilio (VD: 0912345678 -> +84912345678)"""
    if not phone:
        return None
    cleaned = re.sub(r"[^\d+]", "", str(phone).strip())
    if cleaned.startswith("+") and len(cleaned) >= 10:
        return cleaned
    if cleaned.startswith("84") and len(cleaned) >= 11:
        return f"+{cleaned}"
    if cleaned.startswith("0") and len(cleaned) >= 9:
        return f"+84{cleaned[1:]}"
    return None


def send_email_sendgrid(to_email, subject, html_content):
    """Gửi email qua SendGrid API"""
    if not to_email:
        return False, "Không có email người nhận."

    api_key = os.environ.get("SENDGRID_API_KEY", "").strip()
    from_email = os.environ.get("SENDGRID_FROM_EMAIL", "").strip()
    if not api_key or not from_email:
        print("[SendGrid] Bỏ qua: chưa cấu hình SENDGRID_API_KEY hoặc SENDGRID_FROM_EMAIL trong .env")
        return False, "Chưa cấu hình SendGrid."

    try:
        from sendgrid import SendGridAPIClient
        from sendgrid.helpers.mail import Mail
    except ImportError:
        print("[SendGrid] Chưa cài thư viện: pip install sendgrid")
        return False, "Chưa cài đặt sendgrid."

    try:
        message = Mail(
            from_email=from_email,
            to_emails=to_email.strip(),
            subject=subject,
            html_content=html_content,
        )
        sg = SendGridAPIClient(api_key)
        response = sg.send(message)
        if 200 <= response.status_code < 300:
            print(f"[SendGrid] Đã gửi email tới {to_email} (status {response.status_code})")
            return True, "Đã gửi email."
        print(f"[SendGrid] Gửi thất bại (status {response.status_code}): {response.body}")
        return False, f"SendGrid lỗi HTTP {response.status_code}."
    except Exception as exc:
        print(f"[SendGrid] Lỗi gửi email tới {to_email}: {exc}")
        return False, str(exc)


def send_sms_twilio(to_phone, body):
    """Gửi tin nhắn SMS qua Twilio API"""
    formatted_to = _format_vn_phone(to_phone)
    if not formatted_to:
        return False, "Số điện thoại không hợp lệ hoặc bị trống."

    account_sid = os.environ.get("TWILIO_ACCOUNT_SID", "").strip()
    auth_token = os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
    from_phone = os.environ.get("TWILIO_FROM_PHONE", "").strip()
    if not account_sid or not auth_token or not from_phone:
        print("[Twilio] Bỏ qua: chưa cấu hình TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN hoặc TWILIO_FROM_PHONE trong .env")
        return False, "Chưa cấu hình Twilio."

    try:
        from twilio.rest import Client
    except ImportError:
        print("[Twilio] Chưa cài thư viện: pip install twilio")
        return False, "Chưa cài đặt twilio."

    try:
        client = Client(account_sid, auth_token)
        msg = client.messages.create(
            body=body,
            from_=from_phone,
            to=formatted_to,
        )
        print(f"[Twilio] Đã gửi SMS tới {formatted_to} (SID: {msg.sid})")
        return True, "Đã gửi SMS."
    except Exception as exc:
        print(f"[Twilio] Lỗi gửi SMS tới {formatted_to}: {exc}")
        return False, str(exc)


def send_appointment_confirmation(to_email, to_phone, patient_name, appointment_id,
                                  doctor_name, service_names, appointment_date_str, time_slot):
    """Gửi đồng thời Email (SendGrid) và SMS (Twilio) xác nhận đặt lịch thành công"""
    clinic_name = os.environ.get("CLINIC_NAME", "Phòng khám Nha khoa").strip()
    subject = f"[{clinic_name}] Xác nhận lịch khám {appointment_id}"

    safe_name = html.escape(str(patient_name or "Quý khách"))
    safe_id = html.escape(str(appointment_id))
    safe_doctor = html.escape(str(doctor_name))
    safe_services = html.escape(str(service_names))
    safe_date = html.escape(str(appointment_date_str))
    safe_time = html.escape(str(time_slot))
    safe_clinic = html.escape(clinic_name)

    html_content = f"""
    <div style="font-family: Arial, sans-serif; line-height: 1.6; color: #222;">
        <h2 style="color: #0d6efd;">Xác nhận đặt lịch khám thành công</h2>
        <p>Xin chào <strong>{safe_name}</strong>,</p>
        <p>{safe_clinic} xác nhận lịch hẹn của bạn với thông tin sau:</p>
        <ul>
            <li><strong>Mã lịch khám:</strong> {safe_id}</li>
            <li><strong>Ngày khám:</strong> {safe_date}</li>
            <li><strong>Giờ khám:</strong> {safe_time}</li>
            <li><strong>Bác sĩ phụ trách:</strong> {safe_doctor}</li>
            <li><strong>Dịch vụ:</strong> {safe_services}</li>
        </ul>
        <p>Vui lòng đến trước giờ hẹn 10 phút để làm thủ tục. Cảm ơn bạn!</p>
    </div>
    """

    sms_body = (
        f"[{clinic_name}] Dat lich thanh cong! "
        f"Ma: {appointment_id}. "
        f"Ngay: {appointment_date_str} luc {time_slot}. "
        f"BS: {doctor_name}. "
        f"DV: {service_names}."
    )

    email_result = send_email_sendgrid(to_email, subject, html_content) if to_email else (False, "Không có email.")
    sms_result = send_sms_twilio(to_phone, sms_body) if to_phone else (False, "Không có SĐT.")
    return {"email": email_result, "sms": sms_result}


def send_appointment_cancellation(to_email, to_phone, patient_name, appointment_id,
                                  doctor_name, service_names, appointment_date_str, time_slot):
    """Gửi thông báo Email (SendGrid) và SMS (Twilio) khi bệnh nhân hủy lịch"""
    clinic_name = os.environ.get("CLINIC_NAME", "Phòng khám Nha khoa").strip()
    subject = f"[{clinic_name}] Đã hủy lịch khám {appointment_id}"

    safe_name = html.escape(str(patient_name or "Quý khách"))
    safe_id = html.escape(str(appointment_id))
    safe_doctor = html.escape(str(doctor_name))
    safe_services = html.escape(str(service_names))
    safe_date = html.escape(str(appointment_date_str))
    safe_time = html.escape(str(time_slot))
    safe_clinic = html.escape(clinic_name)

    html_content = f"""
    <div style="font-family: Arial, sans-serif; line-height: 1.6; color: #222;">
        <h2 style="color: #dc3545;">Thông báo hủy lịch khám</h2>
        <p>Xin chào <strong>{safe_name}</strong>,</p>
        <p>Lịch hẹn sau tại {safe_clinic} đã được hủy thành công:</p>
        <ul>
            <li><strong>Mã lịch khám:</strong> {safe_id}</li>
            <li><strong>Ngày khám:</strong> {safe_date}</li>
            <li><strong>Giờ khám:</strong> {safe_time}</li>
            <li><strong>Bác sĩ:</strong> {safe_doctor}</li>
            <li><strong>Dịch vụ:</strong> {safe_services}</li>
        </ul>
        <p>Nếu cần đặt lại lịch mới, bạn có thể thao tác trực tiếp trên hệ thống.</p>
    </div>
    """

    sms_body = (
        f"[{clinic_name}] Da huy lich kham. "
        f"Ma: {appointment_id}. "
        f"Ngay: {appointment_date_str} luc {time_slot}. "
        f"BS: {doctor_name}."
    )

    email_result = send_email_sendgrid(to_email, subject, html_content) if to_email else (False, "Không có email.")
    sms_result = send_sms_twilio(to_phone, sms_body) if to_phone else (False, "Không có SĐT.")
    return {"email": email_result, "sms": sms_result}