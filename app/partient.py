#ThanhTuan
from datetime import datetime
from flask import render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user, logout_user
from app import app, dao
from app.services import partient_appointment as appointment_service

# Đổi thành "/login" nếu màn hình đăng nhập trong app/index.py không nằm ở "/"
LOGIN_URL = "/"


def _redirect_if_not_patient(user):
    """Chỉ cho phép vai trò bệnh nhân truy cập /patient/*; sai vai trò sẽ đăng xuất và về đăng nhập."""
    role = getattr(user, "role", None)
    keys = {
        str(v).strip().lower().replace("_", "-")
        for v in (getattr(role, "name", None), getattr(role, "value", None), role)
        if v is not None
    }
    if keys & {"benh-nhan", "patient"}:
        return None

    logout_user()
    flash("Vui lòng đăng nhập bằng tài khoản bệnh nhân để truy cập trang này.", "warning")
    return redirect(LOGIN_URL)


@app.route("/patient/book-appointment", methods=["get", "post"])
@login_required
def book_appointment():
    blocked = _redirect_if_not_patient(current_user)
    if blocked:
        return blocked

    err_msg = None
    msg = None
    patient = dao.get_patient_by_account(current_user)
    today_str = datetime.now().strftime("%Y-%m-%d")

    if request.method.__eq__("POST"):
        fullname = (request.form.get("fullname") or "").strip()
        phone = (request.form.get("phone") or "").strip()
        service_ids = request.form.getlist("service_ids")
        appointment_date = (request.form.get("appointment_date") or "").strip()
        time_slot = (request.form.get("time_slot") or "").strip()

        if not fullname or not phone or not service_ids or not appointment_date or not time_slot:
            err_msg = "Vui lòng nhập đầy đủ thông tin và chọn ít nhất 1 dịch vụ!"
        else:
            success, message = appointment_service.create_appointment(
                account=current_user,
                fullname=fullname,
                phone=phone,
                address=(request.form.get("address") or "").strip(),
                email=(request.form.get("email") or "").strip(),
                dob=request.form.get("dob"),
                gender=request.form.get("gender"),
                service_ids=service_ids,
                doctor_id=request.form.get("doctor_id"),
                appointment_date=appointment_date,
                time_slot=time_slot,
                save_info=bool(request.form.get("save_info")),
            )
            if success:
                msg = message
                patient = dao.get_patient_by_account(current_user)
            else:
                err_msg = message

    return render_template(
        "patient/book_appointment.html",
        patient=patient,
        services=dao.load_clinic_services(),
        doctors=dao.load_doctors_with_name(),
        today=today_str,
        err_msg=err_msg,
        msg=msg,
    )


@app.route("/patient/appointment-history", methods=["get", "post"])
@login_required
def appointment_history():
    blocked = _redirect_if_not_patient(current_user)
    if blocked:
        return blocked

    if request.method.__eq__("POST"):
        appointment_id = request.form.get("appointment_id")
        success, message = appointment_service.cancel_appointment(appointment_id, current_user)
        flash(message, "success" if success else "danger")
        return redirect(url_for("appointment_history"))

    patient = dao.get_patient_by_account(current_user)
    appointments = dao.load_patient_appointments(current_user)
    return render_template("patient/appointment_history.html", patient=patient, appointments=appointments)


@app.route("/patient/payment")
@login_required
def payment():
    blocked = _redirect_if_not_patient(current_user)
    if blocked:
        return blocked

    patient = dao.get_patient_by_account(current_user)
    invoices = dao.load_unpaid_patient_invoices(current_user)

    return render_template("patient/payment.html", patient=patient, invoices=invoices)


@app.route("/patient/logout")
@login_required
def logout_patient():
    logout_user()
    return redirect(LOGIN_URL)