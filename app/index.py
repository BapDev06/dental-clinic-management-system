"""app/index.py — Khai báo trực tiếp các route Flask cho đăng nhập, đăng ký và bác sĩ."""

# NN
from calendar import monthrange
from datetime import date, datetime, timedelta
from functools import wraps
from hmac import compare_digest
from itertools import zip_longest
from secrets import token_urlsafe

from flask import abort, current_app, flash, g, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import SQLAlchemyError

# Thanh Tuấn - 2 dòng
from app import app
from . import dao, db, login

# NN - bo sung
from . import partient

from .services import partient_appointment as appointment_service
from .services import prescription as prescription_service
from .services.clinic import clinic_date
from .services.treatment import CONSULTATION_SERVICE_ID, TreatmentFormError, complete_treatment

# Flask-Login gọi hàm này để nạp lại tài khoản từ phiên đăng nhập.
login.login_view = "login_my_user"
login.login_message = None


@login.user_loader
def load_user(account_id):
    # Trang báo lỗi CSDL không truy vấn lại tài khoản, tránh lỗi lặp lần nữa.
    if g.get("loi_csdl"):
        return None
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
def login_my_user():  # giúp Flask-Login ghi nhận người dùng đã đăng nhập.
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
        # NN -dang nhap thu ngan
        elif account.role == "thu-ngan" and account.employee_id:
            # account.role lấy từ database, còn role lấy từ ô chọn trên giao diện.
            if role != "thu-ngan":
                err_msg = "Vui lòng chọn vai trò Thu ngân."
            else:
                session.clear()
                login_user(account)
                return redirect(url_for("cashier_appointments"))
            # - dang nhap quan li
        elif account.role == "quan-ly" and account.employee_id:
            if role != "quan-ly":
                err_msg = "Vui lòng chọn vai trò Quản lý."
            else:
                session.clear()
                login_user(account)
                return redirect(url_for("manager_revenue"))

    return render_template("Authentication/login.html", err_msg=err_msg, csrf_token=csrf_token)


@app.route("/register", methods=["GET", "POST"])
def register_my_user():
    csrf_token = get_form_token("register_csrf_token")
    err_msg = None
    username = ""
    if request.method == "POST":
        validate_form_token(csrf_token)
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if not username or not password:
            err_msg = "Vui lòng nhập tên tài khoản và mật khẩu."
        elif len(username) > 50 or len(password) > 256:
            err_msg = "Tên tài khoản hoặc mật khẩu vượt quá độ dài cho phép."
        elif password != confirm:
            err_msg = "Mật khẩu xác nhận không khớp!"
        else:
            try:
                if dao.load_account_by_username(username):
                    err_msg = "Tên tài khoản này đã tồn tại!"
                else:
                    # Tạm truyền username làm Patient.name để thỏa cột NOT NULL khi chưa có ô Họ tên
                    dao.register_patient_account(username, username, password)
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


@app.errorhandler(403)
@app.errorhandler(404)
def access_error(error):
    # Trang lỗi luôn dẫn về đúng vai trò, kể cả khi người dùng mở trực tiếp một URL.
    endpoint, label = "login_my_user", "Đăng nhập"
    tokens = {}
    if current_user.is_authenticated:
        if current_user.is_doctor:
            endpoint, label = "appointments", "Danh sách chờ khám"
            tokens["csrf_token"] = doctor_csrf_token()
        elif current_user.role in ("thu-ngan", "quan-ly"):
            if current_user.role == "thu-ngan":
                endpoint, label = "cashier_appointments", "Quản lý lịch hẹn"
            else:
                endpoint, label = "manager_revenue", "Báo cáo doanh thu"
            tokens["staff_logout_token"] = get_form_token("staff_logout_token")
        elif current_user.role in ("benh-nhan", "patient"):
            endpoint, label = "book_appointment", "Đặt lịch khám"

    # Tránh vòng lặp nếu tài khoản không đủ điều kiện vào chính trang của mình.
    if request.endpoint == endpoint:
        endpoint, label = "login_my_user", "Đăng nhập"

    return render_template(
        "errors/access.html", code=error.code, back_url=url_for(endpoint), back_label=label,
        **tokens,
    ), error.code


@app.errorhandler(SQLAlchemyError)
def database_error(error):
    # Nhận các lỗi CSDL mà route chưa tự bắt, kể cả lỗi trong load_user.
    # Chi tiết lỗi chỉ ghi ở terminal, không đưa lên màn hình.
    current_app.logger.error("Lỗi cơ sở dữ liệu", exc_info=error)
    g.loi_csdl = True
    return render_template(
        "errors/database.html",
        la_bao_cao=request.endpoint == "manager_revenue",
    ), 503


def validate_doctor_form():
    csrf_token = session.get("doctor_csrf_token")
    submitted_token = request.form.get("csrf_token", "")
    if not csrf_token or not compare_digest(csrf_token.encode(), submitted_token.encode()):
        abort(400, description="Biểu mẫu đã hết hiệu lực. Vui lòng tải lại trang.")


@app.route("/doctor/logout", methods=["POST"])  # route đăng xuất bác sĩ, xóa token CSRF và chuyển về trang đăng nhập.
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
    has_prescription = False
    if saved_treatment is not None:
        if saved_treatment.doctor_id != doctor_id:
            abort(404, description="Không tìm thấy phiếu điều trị.")
        service_details = dao.load_treatment_details(saved_treatment.id)
        # Ca chưa có đơn thuốc được chọn kê thuốc hoặc kết thúc mà không kê.
        has_prescription = dao.load_prescription(saved_treatment.id) is not None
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
        has_prescription=has_prescription,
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
    # Giữ nguyên ba ô số để Flask phát hiện cả khoảng trắng khi gửi trực tiếp.
    rows = [
        {
            field: value if field in ("dose", "days", "quantity") else value.strip()
            for field, value in zip(PRESCRIPTION_FIELDS, values, strict=True)
        }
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
        dose_units=prescription_service.DOSE_UNITS,
        details=details, rows=rows or [dict.fromkeys(PRESCRIPTION_FIELDS, "")],
        instructions=instructions, csrf_token=doctor_csrf_token(), error=error,
    ), status_code


# NN

def cashier_nav(tab_dang_mo):
    # Mỗi mục gồm: tên tab, đường dẫn và tab đó có đang mở hay không.
    return [
        (
            "Quản lý lịch hẹn và tiếp nhận",
            url_for("cashier_appointments"),
            tab_dang_mo == "lich_hen"
        ),
        (
            "Hóa đơn và thanh toán",
            url_for("cashier_invoices"),
            tab_dang_mo == "hoa_don"
        )
    ]


@app.route("/cashier/invoices", methods=["GET", "POST"])
@login_required
def cashier_invoices():
    if current_user.role != "thu-ngan" or not current_user.employee_id:
        abort(403)

    # Dùng lại hai hàm bảo vệ form nhóm đã viết cho trang đăng nhập.
    csrf_token = get_form_token("cashier_csrf_token")

    if request.method == "POST":
        validate_form_token(csrf_token)

        ma_lich = request.form.get("maLK", "").strip()
        thao_tac = request.form.get("thao_tac")

        try:
            if thao_tac == "lap":
                ma_hd = dao.create_cashier_invoice(ma_lich, current_user.employee_id)
                flash("Đã lập hóa đơn " + ma_hd + ".")

            elif thao_tac == "xac_nhan":
                phuong_thuc = request.form.get("phuong_thuc", "")
                tien_khach_dua = request.form.get("tien_khach_dua", "").strip()

                tien_thoi = dao.confirm_cashier_payment(
                    ma_lich, current_user.employee_id, phuong_thuc, tien_khach_dua
                )

                if tien_thoi is None:
                    flash("Đã xác nhận thanh toán chuyển khoản.")
                else:
                    so_tien = "{:,.0f}".format(tien_thoi).replace(",", ".")
                    flash("Đã thanh toán. Tiền thối lại: " + so_tien + " đ.")

            else:
                abort(400)

        except ValueError as loi:
            db.session.rollback()
            flash(str(loi))

        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception("Không lưu được hóa đơn")
            flash("Chưa lưu được hóa đơn. Vui lòng tra cứu lại và thử lại.")

        # Sau khi bấm nút, quay về đúng lịch vừa mở.
        # Nhờ vậy bấm F5 chỉ tải lại trang tra cứu.
        return redirect(url_for("cashier_invoices", maLK=ma_lich))

    # Phần GET vẫn làm nhiệm vụ tra cứu như bài trước.
    ma_lich = request.args.get("maLK", "").strip()
    ket_qua = None
    loi = None

    if ma_lich:
        ket_qua = dao.load_cashier_visit(ma_lich)
        if ket_qua is None:
            loi = "Không tìm thấy mã lịch khám."

    return render_template(
        "cashier/invoices.html",
        ds_chua_thanh_toan=dao.load_unpaid_invoices(),  # Dòng mới
        ma_lich=ma_lich,
        ket_qua=ket_qua,
        loi=loi,
        csrf_token=csrf_token,
        staff_logout_token=get_form_token("staff_logout_token"),
        nav_items=cashier_nav("hoa_don")
    )


@app.route("/staff/logout", methods=["POST"])
@login_required
def logout_staff():
    # Chỉ hai vai trò này dùng nút đăng xuất của nhân viên.
    if current_user.role not in ("thu-ngan", "quan-ly"):
        abort(403)

    validate_form_token(get_form_token("staff_logout_token"))
    logout_user()
    session.clear()
    return redirect(url_for("login_my_user"))


@app.route("/manager/revenue")
@login_required
def manager_revenue():
    # Kiểm tra cả khi người dùng tự gõ địa chỉ /manager/revenue.
    if current_user.role != "quan-ly" or not current_user.employee_id:
        abort(403)

    # Ô chọn tháng của HTML gửi giá trị dạng "2026-11".
    # Khi không có tháng, dùng tháng hiện tại theo giờ Việt Nam.
    thang_nay = clinic_date().replace(day=1)
    thang = request.args.get("thang") or thang_nay.strftime("%Y-%m")
    ma_bac_si = request.args.get("ma_bac_si", "")
    loi_thang = None

    try:
        dau_thang = datetime.strptime(thang, "%Y-%m").date()
        so_ngay = monthrange(dau_thang.year, dau_thang.month)[1]
        dau_thang_sau = dau_thang + timedelta(days=so_ngay)
    except (ValueError, OverflowError):
        # Tháng sai thì báo ngay trên trang và quay về tháng hiện tại.
        loi_thang = "Tháng báo cáo không hợp lệ. Đang hiển thị tháng hiện tại."
        dau_thang = thang_nay
        so_ngay = monthrange(dau_thang.year, dau_thang.month)[1]
        dau_thang_sau = dau_thang + timedelta(days=so_ngay)

    # Đưa về đúng dạng "2026-01" để ô chọn tháng hiển thị được.
    thang = dau_thang.isoformat()[:7]

    # Hàm lấy danh sách bác sĩ đã có sẵn trong dao.py của nhóm.
    ds_bac_si = dao.load_doctors_with_name()
    hoa_don = dao.load_revenue_invoices(dau_thang, dau_thang_sau, ma_bac_si)

    # Tạo sẵn từng ngày để ngày không có khách vẫn hiện doanh thu 0.
    theo_ngay = {}
    for i in range(so_ngay):
        ngay = dau_thang + timedelta(days=i)
        theo_ngay[ngay] = {"doanh_thu": 0, "so_hoa_don": 0}

    tong_doanh_thu = 0
    benh_nhan = set()

    for hd in hoa_don:
        ngay = hd.ngay_thu.date()
        theo_ngay[ngay]["doanh_thu"] += hd.so_tien
        theo_ngay[ngay]["so_hoa_don"] += 1
        tong_doanh_thu += hd.so_tien
        benh_nhan.add(hd.ma_benh_nhan)

    so_hoa_don = len(hoa_don)
    trung_binh_hoa_don = 0
    if so_hoa_don > 0:
        trung_binh_hoa_don = tong_doanh_thu / so_hoa_don

    # Mỗi phần tử gồm ngày và số liệu của ngày đó.
    # Ví dụ: (ngày 01/11, {"doanh_thu": 300000, "so_hoa_don": 1})
    ds_ngay = list(theo_ngay.items())

    # Biểu đồ dùng đơn vị triệu đồng giống MockFlow.
    nhan_ngay = []
    doanh_thu_trieu = []

    # Khung tổng kết vẫn dùng đơn vị đồng.
    tien_tung_ngay = []

    for ngay, dong in ds_ngay:
        tien = dong["doanh_thu"]
        nhan_ngay.append(ngay.day)
        doanh_thu_trieu.append(float(tien / 1000000))
        tien_tung_ngay.append(tien)

    cao_nhat = max(tien_tung_ngay)
    thap_nhat = min(tien_tung_ngay)
    trung_binh_ngay = tong_doanh_thu / so_ngay

    # Bảng chi tiết hiển thị 8 ngày mỗi trang.
    moi_trang = 8
    tong_trang = (so_ngay + moi_trang - 1) // moi_trang

    trang = request.args.get("trang", 1, type=int)
    trang = max(1, min(trang, tong_trang))

    bat_dau = (trang - 1) * moi_trang
    ket_thuc = min(bat_dau + moi_trang, so_ngay)
    chi_tiet_trang = ds_ngay[bat_dau:ket_thuc]

    return render_template(
        "manager/revenue.html",
        thang=thang,
        loi_thang=loi_thang,
        ma_bac_si=ma_bac_si,
        ds_bac_si=ds_bac_si,
        nhan_ngay=nhan_ngay,
        doanh_thu_trieu=doanh_thu_trieu,
        cao_nhat=cao_nhat,
        thap_nhat=thap_nhat,
        trung_binh_ngay=trung_binh_ngay,
        so_ngay=so_ngay,
        chi_tiet_trang=chi_tiet_trang,
        trang=trang,
        tong_trang=tong_trang,
        tu_dong=bat_dau + 1,
        den_dong=ket_thuc,
        tong_doanh_thu=tong_doanh_thu,
        so_hoa_don=so_hoa_don,
        so_benh_nhan=len(benh_nhan),
        trung_binh_hoa_don=trung_binh_hoa_don,
        staff_logout_token=get_form_token("staff_logout_token"),
        nav_items=[
            ("Báo cáo doanh thu", url_for("manager_revenue"), True)
        ]
    )


@app.route("/cashier/appointments", methods=["GET", "POST"])
@login_required
def cashier_appointments():
    # Kiểm tra quyền thu ngân
    if current_user.role != "thu-ngan" or not current_user.employee_id:
        abort(403)

    csrf_token = get_form_token("reception_csrf_token")

    # NN - Nhận thông tin tìm kiếm từ URL
    kw = request.args.get("kw", "").strip()
    ngay = request.args.get("ngay", "")
    trang_thai = request.args.get("trang_thai", "")
    page = max(1, request.args.get("page", 1, type=int))

    # Chuyển chuỗi ngày thành kiểu date
    ngay_kham = None

    if ngay:
        try:
            ngay_kham = date.fromisoformat(ngay)
        except ValueError:
            ngay = ""

    # Xử lý duyệt lịch và tiếp nhận
    if request.method == "POST":
        validate_form_token(csrf_token)

        ma_lich = request.form.get("ma_lich", "").strip()
        thao_tac = request.form.get("thao_tac", "")

        try:
            dao.update_reception_status(
                ma_lich, thao_tac, current_user.employee_id
            )

            if thao_tac == "duyet":
                flash(f"Đã duyệt lịch {ma_lich}.")
            else:
                flash(f"Đã tiếp nhận bệnh nhân của lịch {ma_lich}.")

        except ValueError as loi:
            db.session.rollback()
            flash(str(loi))

        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception("Lỗi cập nhật lịch hẹn")
            flash("Chưa cập nhật được lịch hẹn. Vui lòng thử lại.")

        # Giữ lại thông tin tìm kiếm sau khi thao tác
        return redirect(url_for(
            "cashier_appointments",
            kw=kw,
            ngay=ngay,
            trang_thai=trang_thai,
            page=page
        ))

    # Lấy danh sách từ DAO
    phan_trang = dao.load_reception_appointments(
        kw=kw,
        ngay_kham=ngay_kham,
        trang_thai=trang_thai,
        page=page
    )

    return render_template(
        "cashier/appointments.html",
        ds_lich=phan_trang.items,
        phan_trang=phan_trang,
        kw=kw,
        ngay=ngay,
        trang_thai=trang_thai,
        hom_nay=clinic_date(),
        csrf_token=csrf_token,
        staff_logout_token=get_form_token("staff_logout_token"),
        nav_items=cashier_nav("lich_hen")
    )


# NN - Thu ngân đặt lịch tại quầy
@app.route("/cashier/book-appointment", methods=["GET", "POST"])
@login_required
def cashier_book_appointment():
    # Chỉ tài khoản thu ngân được truy cập
    if current_user.role != "thu-ngan" or not current_user.employee_id:
        abort(403)

    csrf_token = get_form_token("counter_booking_token")
    err_msg = None

    if request.method == "POST":
        validate_form_token(csrf_token)

        # Lấy thông tin từ form
        ma_bn = request.form.get("ma_bn", "")
        fullname = request.form.get("fullname", "").strip()
        phone = request.form.get("phone", "").strip()

        service_ids = request.form.getlist("service_ids")
        doctor_id = request.form.get("doctor_id", "")
        appointment_date = request.form.get("appointment_date", "")
        time_slot = request.form.get("time_slot", "")

        # Nếu là bệnh nhân mới thì phải nhập họ tên và SĐT
        if not ma_bn and (
                not fullname or not phone
                or len(fullname) > 100 or len(phone) > 15
        ):
            err_msg = "Thông tin bệnh nhân mới không hợp lệ."

        elif not service_ids or not doctor_id \
                or not appointment_date or not time_slot:

            err_msg = "Vui lòng chọn đầy đủ thông tin lịch khám."

        elif len(dao.load_clinic_services(service_ids)) != len(set(service_ids)):
            err_msg = "Dịch vụ được chọn không hợp lệ."

        else:
            # Sử dụng lại hàm đặt lịch của nhóm
            success, message = appointment_service.create_appointment(
                account=None,
                fullname=fullname,
                phone=phone,
                address="",
                email="",
                dob=None,
                gender=None,
                service_ids=service_ids,
                doctor_id=doctor_id,
                appointment_date=appointment_date,
                time_slot=time_slot,

                # Chỉ lưu thông tin đối với bệnh nhân mới
                save_info=not ma_bn,

                cashier_id=current_user.employee_id,
                counter_patient_id=ma_bn
            )

            if success:
                flash(message)

                return redirect(url_for(
                    "cashier_appointments"
                ))

            err_msg = message

    return render_template(
        "cashier/book_appointment.html",
        patients=dao.load_reception_patients(),
        services=dao.load_clinic_services(),
        doctors=dao.load_doctors_with_name(),
        time_slots=appointment_service.ALL_TIME_SLOTS,
        hom_nay=clinic_date(),
        err_msg=err_msg,
        csrf_token=csrf_token,
        staff_logout_token=get_form_token("staff_logout_token"),
        nav_items=cashier_nav("lich_hen")
    )


if __name__ == "__main__":
    app.run(debug=True)
