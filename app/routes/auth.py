from flask import Blueprint, redirect, render_template, request, url_for


auth = Blueprint("auth", __name__)


@auth.get("/")
@auth.route("/login", methods=["GET", "POST"])
def login_my_user():
    return render_template("Authentication/login.html")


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
