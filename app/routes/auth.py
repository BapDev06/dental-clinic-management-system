from hmac import compare_digest
from secrets import token_urlsafe

from flask import Blueprint, abort, current_app, redirect, render_template, request, session, url_for
from flask_login import login_user

from .. import dao


auth = Blueprint("auth", __name__)


@auth.get("/")
@auth.route("/login", methods=["GET", "POST"])
def login_my_user():
    csrf_token = None
    err_msg = None
    if current_app.secret_key:
        csrf_token = session.get("login_csrf_token")
        if not csrf_token:
            csrf_token = token_urlsafe(32)
            session["login_csrf_token"] = csrf_token

    if request.method == "POST":
        if csrf_token is None:
            abort(503, description="Cần cấu hình SECRET_KEY để đăng nhập.")
        submitted_token = request.form.get("csrf_token", "")
        if not compare_digest(csrf_token.encode(), submitted_token.encode()):
            abort(400, description="Biểu mẫu đã hết hiệu lực. Vui lòng mở lại trang đăng nhập.")

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        account = dao.authenticate_account(username, password) if username and password else None
        if account is None:
            err_msg = "Tên tài khoản hoặc mật khẩu không đúng."
        elif not account.is_doctor:
            err_msg = "Khu vực làm việc cho vai trò này chưa được triển khai."
        elif request.form.get("role") != "bac-si":
            err_msg = "Vui lòng chọn vai trò Bác sĩ cho tài khoản này."
        elif not account.employee_id or dao.load_doctor_name(account.employee_id) is None:
            err_msg = "Tài khoản chưa được liên kết với hồ sơ bác sĩ."
        else:
            session.clear()
            login_user(account)
            return redirect(url_for("doctor.appointments"))

    return render_template("Authentication/login.html", err_msg=err_msg, csrf_token=csrf_token)


@auth.route("/register", methods=["GET", "POST"])
def register_my_user():
    err_msg = None
    if request.method == "POST":
        password = request.form.get("password")
        confirm = request.form.get("confirm")
        if password and password == confirm:
            # Lưu tài khoản vào MySQL khi triển khai chức năng đăng ký.
            return redirect(url_for("auth.login_my_user"))
        err_msg = "Mật khẩu xác nhận không khớp!"

    return render_template("Authentication/register.html", err_msg=err_msg)
