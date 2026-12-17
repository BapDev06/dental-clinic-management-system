"""app/index.py — Khai báo trực tiếp các route Flask cho đăng nhập, đăng ký và bác sĩ."""

from functools import wraps
from hmac import compare_digest
from itertools import zip_longest
from secrets import token_urlsafe

from flask import abort, current_app, flash, g, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import SQLAlchemyError

from . import app, dao, db, login
from .services import prescription as prescription_service
from .services.treatment import CONSULTATION_SERVICE_ID, TreatmentFormError, complete_treatment

#Thanh Tuấn - 2 dòng
from app import app, partient

# Flask-Login gọi hàm này để nạp lại tài khoản từ phiên đăng nhập.
login.login_view = "login_my_user"
login.login_message = None


@login.user_loader
def load_user(account_id):
    return dao.load_account(account_id)


# Route tài khoản đăng ký trực tiếp trên app, theo cách tổ chức bài mẫu N1.
def get_form_token(session_key):
    if not current_app.secret_key:
        return None

    csrf_token = session.get(session_key)
    if not csrf_token:
        csrf_token = token_urlsafe(32)
        session[session_key] = csrf_token
    return csrf_token


def validate_form_token(csrf_token):
    if csrf_token is None:
        abort(503, description="Cần cấu hình SECRET_KEY để gửi biểu mẫu.")
    submitted_token = request.form.get("csrf_token", "")
    if not compare_digest(csrf_token.encode(), submitted_token.encode()):
        abort(400, description="Biểu mẫu đã hết hiệu lực. Vui lòng tải lại trang.")


@app.route("/")
@app.route("/login", methods=["GET", "POST"])
def login_my_user(): #giúp Flask-Login ghi nhận người dùng đã đăng nhập.
    csrf_token = get_form_token("login_csrf_token")
    err_msg = None
    if request.method == "POST":
        validate_form_token(csrf_token)

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role")
        account = dao.authenticate_account(username, password) if username and password else None

        if account is None:
            err_msg = "Tên tài khoản hoặc mật khẩu không đúng."
        elif account.is_doctor:
            if role != "bac-si":
                err_msg = "Vui lòng chọn vai trò Bác sĩ cho tài khoản này."
            elif not account.employee_id or dao.load_doctor_name(account.employee_id) is None:
                err_msg = "Tài khoản chưa được liên kết với hồ sơ bác sĩ."
            else:
                session.clear()
                login_user(account)
                return redirect(url_for("appointments"))

        # Thanh Tuấn - đăng nhập bệnh nhân
        elif account.employee_id is None:
            if role not in ("benh-nhan", "patient"):
                err_msg = "Vui lòng chọn vai trò Bệnh nhân cho tài khoản này."
            else:
                session.clear()
                login_user(account)
                return redirect(url_for("book_appointment"))
        else:
            # Phần này quản lý và thu ngân để xử lý đăng nhập và chuyển sang trang mới nha Nghĩa
            err_msg = "Khu vực làm việc cho vai trò này chưa được triển khai."

    return render_template("Authentication/login.html", err_msg=err_msg, csrf_token=csrf_token)


@app.route("/register", methods=["GET", "POST"])
def register_my_user():
    csrf_token = get_form_token("register_csrf_token")
    err_msg = None
    fullname = ""
    username = ""
    if request.method == "POST":
        validate_form_token(csrf_token)
        fullname = request.form.get("fullname", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not fullname or not username or not password:
            err_msg = "Vui lòng nhập họ tên, tên tài khoản và mật khẩu."
        elif len(fullname) > 100 or len(username) > 50 or len(password) > 256:
            err_msg = "Họ tên, tên tài khoản hoặc mật khẩu vượt quá độ dài cho phép."
        elif password != confirm:
            err_msg = "Mật khẩu xác nhận không khớp!"
        else:
            try:
                if dao.load_account_by_username(username):
                    err_msg = "Tên tài khoản này đã tồn tại!"
                else:
                    dao.register_patient_account(fullname, username, password)
            except SQLAlchemyError:
                db.session.rollback()
                err_msg = "Chưa thể đăng ký tài khoản. Vui lòng kiểm tra tên tài khoản hoặc thử lại."

            if err_msg is None:
                flash("Đăng ký tài khoản bệnh nhân thành công.", "success")
                return redirect(url_for("login_my_user"), code=303)

    return render_template(
        "Authentication/register.html",
        err_msg=err_msg,
        csrf_token=csrf_token,
        fullname=fullname,
        username=username,
    )


# Route bác sĩ dùng chung kiểm tra đăng nhập và quyền cho từng yêu cầu.
def doctor_required(view):
    """Chỉ áp dụng kiểm tra quyền cho các route bác sĩ."""
    @login_required
    @wraps(view)
    def guarded_view(*args, **kwargs):
        if not current_user.is_doctor or not current_user.employee_id:
            abort(403)

        g.doctor_name = dao.load_doctor_name(current_user.employee_id)
        if g.doctor_name is None:
            abort(403)

        return view(*args, **kwargs)

    return guarded_view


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


@app.route("/doctor/logout", methods=["POST"]) #route đăng xuất bác sĩ, xóa token CSRF và chuyển về trang đăng nhập.
@doctor_required
def logout_doctor():
    # Chỉ nhận yêu cầu từ biểu mẫu trong phiên bác sĩ đang đăng nhập.
    validate_doctor_form()
    logout_user()
    session.pop("doctor_csrf_token", None)
    return redirect(url_for("login_my_user"), code=303)


@app.route("/doctor/appointments", methods=["GET"])
@doctor_required
def appointments():
    # Hiển thị một dòng cho mỗi mã lịch, kèm tất cả dịch vụ đã đăng ký.
    waiting, in_progress = dao.load_doctor_queue(current_user.employee_id)
    return render_template(
        "doctor/appointments.html",
        doctor_name=g.doctor_name,
        appointments=waiting,
        in_progress_appointments=in_progress,
        completed_appointments=dao.load_completed_appointments(current_user.employee_id),
        csrf_token=doctor_csrf_token(),
    )


@app.route("/doctor/appointments/<appointment_id>/call", methods=["POST"])
@doctor_required
def call_appointment(appointment_id):
    validate_doctor_form()

    try:
        status = dao.start_appointment(current_user.employee_id, appointment_id)
    except dao.AppointmentCallError as error:
        db.session.rollback()
        abort(409, description=str(error))
    except SQLAlchemyError:
        db.session.rollback()
        abort(503, description="Chưa cập nhật được lịch khám. Vui lòng thử lại.")

    if status is None:
        abort(404, description="Không tìm thấy lịch khám.")
    return redirect(url_for("treatment", appointment_id=appointment_id), code=303)


@app.route("/doctor/appointments/<appointment_id>/treatment", methods=["GET"])
@doctor_required
def treatment(appointment_id):
    return render_treatment_page(appointment_id)


@app.route("/doctor/appointments/<appointment_id>/treatment", methods=["POST"])
@doctor_required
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
        status, new_treatment_id = complete_treatment(current_user.employee_id, appointment_id, **form)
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
    if status not in ("DA_KHAM", "ALREADY_SAVED"):
        abort(409, description="Chỉ lưu phiếu điều trị cho ca đang khám.")

    # Chỉ thông báo một lần cho đúng phiếu vừa được ghi thành công.
    if new_treatment_id:
        flash(f"Lưu phiếu điều trị {new_treatment_id} thành công.", f"treatment_{new_treatment_id}")
    return redirect(url_for("treatment", appointment_id=appointment_id), code=303)


def render_treatment_page(appointment_id, *, form=None, error=None, status_code=200):
    # Chỉ bác sĩ được giao ca mới được mở phiếu và xem lịch sử của bệnh nhân này.
    doctor_id = current_user.employee_id
    appointment = dao.load_doctor_appointment(doctor_id, appointment_id)
    if appointment is None:
        abort(404, description="Không tìm thấy lịch khám.")
    if appointment["status"] not in {"DANG_KHAM", "DA_KHAM"}:
        abort(409, description="Chỉ mở phiếu điều trị cho ca đang khám hoặc đã khám.")

    # Kiểm tra phiếu cả khi lịch chưa cập nhật trạng thái. Chỉ tác giả được xem.
    saved_treatment = dao.load_appointment_treatment(appointment["code"])
    service_details = []
    services = []
    consultation_service = None
    if saved_treatment is not None:
        if saved_treatment.doctor_id != doctor_id:
            abort(404, description="Không tìm thấy phiếu điều trị.")
        service_details = dao.load_treatment_details(saved_treatment.id)
    elif appointment["status"] == "DA_KHAM":
        abort(404, description="Không tìm thấy phiếu điều trị đã lưu.")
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
        history=dao.load_patient_treatment_history(appointment["patient_id"], appointment["code"]),
        saved_treatment=saved_treatment,
        service_details=service_details,
        consultation_service=consultation_service,
        services=services,
        form=form or {"diagnosis": "", "plan": "", "notes": "", "service_ids": []},
        error=error,
    ), status_code


PRESCRIPTION_FIELDS = ("medication_id", "dose", "dose_unit", "days", "quantity")


@app.route("/doctor/appointments/<appointment_id>/prescription", methods=["GET"])
@doctor_required
def prescription(appointment_id):
    return render_prescription_page(appointment_id)


@app.route("/doctor/appointments/<appointment_id>/prescription", methods=["POST"])
@doctor_required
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
        status, new_prescription_id = prescription_service.save_prescription(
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
    if status == "INVOICED":
        db.session.rollback()
        return render_prescription_page(appointment_id, status_code=409)
    if status != "SAVED":
        abort(409, description="Chỉ kê thuốc sau khi phiếu điều trị đã được lưu.")
    # Gửi lại đơn cũ sẽ không có mã mới nên không báo thành công lần nữa.
    if new_prescription_id:
        flash(f"Lưu phiếu kê thuốc {new_prescription_id} thành công.", f"prescription_{new_prescription_id}")
    return redirect(url_for("prescription", appointment_id=appointment_id), code=303)


def render_prescription_page(appointment_id, *, rows=None, instructions="", error=None, status_code=200):
    doctor_id = current_user.employee_id
    try:
        # Chỉ mở hồ sơ của ca đã hoàn tất do bác sĩ hiện tại phụ trách.
        appointment = dao.load_doctor_appointment(doctor_id, appointment_id)
        if appointment is None:
            abort(404, description="Không tìm thấy lịch khám.")
        if appointment["status"] != "DA_KHAM":
            abort(409, description="Chỉ kê thuốc sau khi phiếu điều trị đã được lưu.")
        treatment = dao.load_doctor_treatment(doctor_id, appointment["code"])
        if treatment is None:
            abort(404, description="Không tìm thấy phiếu điều trị đã lưu.")

        # Hiển thị dịch vụ bác sĩ đã lưu trên phiếu điều trị của ca này.
        treatment_services = dao.load_treatment_details(treatment.id)
        saved_prescription = dao.load_prescription(treatment.id)
        medications = []
        details = []
        # Đơn cũ luôn xem được. Chỉ kiểm tra hóa đơn khi chuẩn bị kê mới.
        lock_reason = None
        if saved_prescription:
            if saved_prescription.doctor_id != doctor_id:
                abort(404, description="Không tìm thấy phiếu kê thuốc.")
            details = dao.load_prescription_details(saved_prescription.id)
        else:
            lock_reason = prescription_service.prescription_lock_reason(treatment.id)
        if not saved_prescription and not lock_reason:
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
        treatment=treatment, treatment_services=treatment_services,
        saved_prescription=saved_prescription, medications=medications, lock_reason=lock_reason,
        details=details, rows=rows or [dict.fromkeys(PRESCRIPTION_FIELDS, "")],
        instructions=instructions, csrf_token=doctor_csrf_token(), error=error,
    ), status_code


if __name__ == "__main__":
    app.run(debug=True)
