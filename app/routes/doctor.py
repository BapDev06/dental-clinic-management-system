"""app/routes/doctor.py — Kiểm tra quyền bác sĩ và xử lý lịch, phiếu điều trị, phiếu kê thuốc."""
"""Code by: Ngo Nhat Tuan"""

from hmac import compare_digest
from itertools import zip_longest
from secrets import token_urlsafe

from flask import Blueprint, abort, g, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError

from .. import dao
from ..extensions import db
from ..services import prescription as prescription_service
from ..services.treatment import CONSULTATION_SERVICE_ID, TreatmentFormError, complete_treatment


doctor = Blueprint("doctor", __name__, url_prefix="/doctor")


@doctor.before_request
@login_required
def require_doctor():
    if not current_user.is_doctor or not current_user.employee_id:
        abort(403)

    g.doctor_name = dao.load_doctor_name(current_user.employee_id)
    if g.doctor_name is None:
        abort(403)


def doctor_csrf_token():
    csrf_token = session.get("doctor_csrf_token")
    if not csrf_token:
        csrf_token = token_urlsafe(32)
        session["doctor_csrf_token"] = csrf_token
    return csrf_token


def validate_doctor_form():
    csrf_token = session.get("doctor_csrf_token")
    submitted_token = request.form.get("csrf_token", "")
    if not csrf_token or not compare_digest(csrf_token.encode(), submitted_token.encode()):
        abort(400, description="Biểu mẫu đã hết hiệu lực. Vui lòng tải lại trang.")


@doctor.get("/appointments")
def appointments():
    return render_template(
        "doctor/appointments.html",
        doctor_name=g.doctor_name,
        appointments=dao.load_waiting_appointments(current_user.employee_id),
        in_progress_appointments=dao.load_in_progress_appointments(current_user.employee_id),
        completed_appointments=dao.load_completed_appointments(current_user.employee_id),
        csrf_token=doctor_csrf_token(),
    )


@doctor.post("/appointments/<appointment_id>/call")
def call_appointment(appointment_id):
    validate_doctor_form()

    try:
        status = dao.start_appointment(current_user.employee_id, appointment_id)
    except SQLAlchemyError:
        db.session.rollback()
        abort(503, description="Chưa cập nhật được lịch khám. Vui lòng thử lại.")

    if status is None:
        abort(404, description="Không tìm thấy lịch khám.")
    if status != "DANG_KHAM":
        abort(409, description="Lịch này không còn ở trạng thái chờ khám.")
    return redirect(url_for("doctor.treatment", appointment_id=appointment_id), code=303)


@doctor.get("/appointments/<appointment_id>/treatment")
def treatment(appointment_id):
    return render_treatment_page(appointment_id)


@doctor.post("/appointments/<appointment_id>/treatment")
def save_treatment(appointment_id):
    # 1. Kiểm tra biểu mẫu và lấy nội dung bác sĩ đã nhập.
    validate_doctor_form()
    form = {
        "diagnosis": request.form.get("diagnosis", "").strip(),
        "plan": request.form.get("plan", "").strip(),
        "notes": request.form.get("notes", "").strip(),
        "service_ids": request.form.getlist("service_ids"),
    }

    # 2. Gọi nghiệp vụ lưu phiếu. Nếu có lỗi, trả lại form cùng dữ liệu đã nhập.
    try:
        status = complete_treatment(current_user.employee_id, appointment_id, **form)
    except TreatmentFormError as error:
        db.session.rollback()
        return render_treatment_page(appointment_id, form=form, error=str(error), status_code=400)
    except SQLAlchemyError:
        db.session.rollback()
        return render_treatment_page(
            appointment_id, form=form, error="Chưa lưu được phiếu điều trị. Vui lòng thử lại.",
            status_code=503,
        )

    # 3. Chuyển về phiên bản đã lưu. Gửi lại POST chỉ mở lại phiếu đã hoàn tất.
    if status is None:
        abort(404, description="Không tìm thấy lịch khám.")
    if status != "DA_KHAM":
        abort(409, description="Chỉ lưu phiếu điều trị cho ca đang khám.")
    return redirect(url_for("doctor.treatment", appointment_id=appointment_id), code=303)


def render_treatment_page(appointment_id, *, form=None, error=None, status_code=200):
    # Chỉ bác sĩ được giao ca mới được mở phiếu và xem lịch sử của bệnh nhân này.
    doctor_id = current_user.employee_id
    appointment = dao.load_doctor_appointment(doctor_id, appointment_id)
    if appointment is None:
        abort(404, description="Không tìm thấy lịch khám.")
    if appointment.status not in {"DANG_KHAM", "DA_KHAM"}:
        abort(409, description="Chỉ mở phiếu điều trị cho ca đang khám hoặc đã khám.")

    saved_treatment = None
    service_details = []
    services = []
    consultation_service = None
    if appointment.status == "DA_KHAM":
        # Phiếu đã hoàn tất dùng dữ liệu và đơn giá đã lưu.
        saved_treatment = dao.load_doctor_treatment(doctor_id, appointment_id)
        if saved_treatment is None:
            abort(404, description="Không tìm thấy phiếu điều trị đã lưu.")
        service_details = dao.load_treatment_details(saved_treatment.id)
    else:
        # Khi đang khám, dùng danh mục hiện tại để bác sĩ chọn dịch vụ thực hiện.
        for service in dao.load_clinic_services():
            if service.id == CONSULTATION_SERVICE_ID:
                consultation_service = service
            else:
                services.append(service)

    return render_template(
        "doctor/treatment.html",
        doctor_name=g.doctor_name,
        appointment=appointment,
        csrf_token=doctor_csrf_token(),
        history=dao.load_patient_treatment_history(appointment.patient_id, appointment_id),
        saved_treatment=saved_treatment,
        service_details=service_details,
        consultation_service=consultation_service,
        services=services,
        form=form or {"diagnosis": "", "plan": "", "notes": "", "service_ids": []},
        error=error,
    ), status_code


PRESCRIPTION_FIELDS = ("medication_id", "dose", "dose_unit", "days", "quantity")


@doctor.get("/appointments/<appointment_id>/prescription")
def prescription(appointment_id):
    return render_prescription_page(appointment_id)


@doctor.post("/appointments/<appointment_id>/prescription")
def save_prescription(appointment_id):
    # 1. Đọc các cột lặp từ form, giữ nguyên từng dòng để hiển thị lại khi có lỗi.
    validate_doctor_form()
    columns = [request.form.getlist(field) for field in PRESCRIPTION_FIELDS]
    rows = [
        dict(zip(PRESCRIPTION_FIELDS, (value.strip() for value in values), strict=True))
        for values in zip_longest(*columns, fillvalue="")
    ]
    instructions = request.form.get("instructions", "").strip()
    if len({len(column) for column in columns}) != 1:
        return render_prescription_page(
            appointment_id, rows=rows, instructions=instructions,
            error="Thông tin các dòng thuốc không đầy đủ. Vui lòng kiểm tra lại.", status_code=400,
        )

    # 2. Gọi nghiệp vụ lưu đơn. Nếu thất bại, rollback trước khi dựng lại form.
    try:
        status = prescription_service.save_prescription(
            current_user.employee_id, appointment_id, rows, instructions
        )
    except prescription_service.PrescriptionFormError as error:
        db.session.rollback()
        return render_prescription_page(
            appointment_id, rows=rows, instructions=instructions, error=str(error), status_code=400,
        )
    except SQLAlchemyError:
        db.session.rollback()
        return render_prescription_page(
            appointment_id, rows=rows, instructions=instructions,
            error="Chưa lưu được phiếu kê thuốc. Vui lòng thử lại.", status_code=503,
        )

    # 3. Mở lại bản đã lưu. Gửi lặp cùng ca vẫn dẫn về đơn cũ.
    if status == "NOT_FOUND":
        abort(404, description="Không tìm thấy phiếu điều trị.")
    if status != "SAVED":
        abort(409, description="Chỉ kê thuốc sau khi phiếu điều trị đã được lưu.")
    return redirect(url_for("doctor.prescription", appointment_id=appointment_id), code=303)


def render_prescription_page(appointment_id, *, rows=None, instructions="", error=None, status_code=200):
    doctor_id = current_user.employee_id
    try:
        # Chỉ mở hồ sơ của ca đã hoàn tất do bác sĩ hiện tại phụ trách.
        appointment = dao.load_doctor_appointment(doctor_id, appointment_id)
        if appointment is None:
            abort(404, description="Không tìm thấy lịch khám.")
        if appointment.status != "DA_KHAM":
            abort(409, description="Chỉ kê thuốc sau khi phiếu điều trị đã được lưu.")
        treatment = dao.load_doctor_treatment(doctor_id, appointment_id)
        if treatment is None:
            abort(404, description="Không tìm thấy phiếu điều trị đã lưu.")

        saved_prescription = dao.load_prescription(treatment.id)
        medications = []
        details = []
        if saved_prescription:
            if saved_prescription.doctor_id != doctor_id:
                abort(404, description="Không tìm thấy phiếu kê thuốc.")
            details = dao.load_prescription_details(saved_prescription.id)
        else:
            today = prescription_service.clinic_date()
            medications = [
                (item, prescription_service.medication_rejection(item, today))
                for item in dao.load_medications()
            ]
    except SQLAlchemyError:
        db.session.rollback()
        abort(503, description="Chưa truy xuất được dữ liệu kê thuốc. Vui lòng thử lại.")

    return render_template(
        "doctor/prescription.html", doctor_name=g.doctor_name, appointment=appointment,
        treatment=treatment, saved_prescription=saved_prescription, medications=medications,
        details=details, rows=rows or [dict.fromkeys(PRESCRIPTION_FIELDS, "")],
        instructions=instructions, csrf_token=doctor_csrf_token(), error=error,
    ), status_code
