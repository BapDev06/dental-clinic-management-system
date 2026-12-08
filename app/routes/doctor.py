"""app/routes/doctor.py — Kiểm tra quyền bác sĩ, hiển thị lịch, gọi khám và mở phiếu điều trị."""
"""Code by: Ngo Nhat Tuan"""

from hmac import compare_digest
from secrets import token_urlsafe

from flask import Blueprint, abort, g, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import SQLAlchemyError

from .. import dao
from ..extensions import db


doctor = Blueprint("doctor", __name__, url_prefix="/doctor")


@doctor.before_request
@login_required
def require_doctor():
    if not current_user.is_doctor or not current_user.employee_id:
        abort(403)

    g.doctor_name = dao.load_doctor_name(current_user.employee_id)
    if g.doctor_name is None:
        abort(403)


@doctor.get("/appointments")
def appointments():
    csrf_token = session.get("doctor_csrf_token")
    if not csrf_token:
        csrf_token = token_urlsafe(32)
        session["doctor_csrf_token"] = csrf_token

    return render_template(
        "doctor/appointments.html",
        doctor_name=g.doctor_name,
        appointments=dao.load_waiting_appointments(current_user.employee_id),
        in_progress_appointments=dao.load_in_progress_appointments(current_user.employee_id),
        csrf_token=csrf_token,
    )


@doctor.post("/appointments/<appointment_id>/call")
def call_appointment(appointment_id):
    csrf_token = session.get("doctor_csrf_token")
    submitted_token = request.form.get("csrf_token", "")
    if not csrf_token or not compare_digest(csrf_token.encode(), submitted_token.encode()):
        abort(400, description="Biểu mẫu đã hết hiệu lực. Vui lòng tải lại danh sách khám.")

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
    appointment = dao.load_doctor_appointment(current_user.employee_id, appointment_id)
    if appointment is None:
        abort(404, description="Không tìm thấy lịch khám.")
    if appointment.status != "DANG_KHAM":
        abort(409, description="Chỉ mở phiếu điều trị cho ca đang khám.")
    return render_template(
        "doctor/treatment.html",
        doctor_name=g.doctor_name,
        appointment=appointment,
    )
