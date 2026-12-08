from flask import render_template, request, redirect
from DentalClinicApp import app


@app.route("/")
@app.route("/login", methods=["get", "post"])
def login_my_user():
    err_msg = None
    if request.method.__eq__("POST"):
        role = request.form.get("role")
        user = request.form.get("username")
        password = request.form.get("password")
    return render_template("Authentication/login.html", err_msg=err_msg)

@app.route("/register", methods=["get", "post"])
def register_my_user():
    err_msg = None
    if request.method.__eq__("POST"):
        password = request.form.get("password")
        confirm = request.form.get("confirm")

        if password.__eq__(confirm):
            # Sau này lưu dữ liệu vào database ở đây
            return redirect("/login")
        else:
            err_msg = "Mật khẩu xác nhận không khớp!"
    return render_template("Authentication/register.html", err_msg=err_msg)


if __name__ == "__main__":
    app.run(debug=True,port=2222)