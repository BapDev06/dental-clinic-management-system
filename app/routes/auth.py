"""app/routes/auth.py — Xử lý biểu mẫu đăng nhập và đăng ký bệnh nhân, kiểm tra dữ liệu và CSRF."""
"""Code by: Ngo Nhat Tuan"""
from hmac import compare_digest
from secrets import token_urlsafe

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import login_user
from sqlalchemy.exc import SQLAlchemyError

from .. import dao
from ..extensions import db


auth = Blueprint("auth", __name__)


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


@auth.get("/")
@auth.route("/login", methods=["GET", "POST"])
def login_my_user():
    csrf_token = get_form_token("login_csrf_token")
    err_msg = None
    if request.method == "POST":
        validate_form_token(csrf_token)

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
                return redirect(url_for("auth.login_my_user"), code=303)

    return render_template(
        "Authentication/register.html",
        err_msg=err_msg,
        csrf_token=csrf_token,
        fullname=fullname,
        username=username,
    )
