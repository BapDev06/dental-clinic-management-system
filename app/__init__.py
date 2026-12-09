"""app/__init__.py — Khởi tạo ứng dụng Flask, MySQL và Flask-Login dùng chung."""

from os import environ
from urllib.parse import quote

from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.secret_key = environ.get("SECRET_KEY")
app.config["SQLALCHEMY_DATABASE_URI"] = (
    f"mysql+pymysql://{quote(environ.get('DB_USER', 'root'), safe='')}:"
    f"{quote(environ['DB_PASSWORD'], safe='')}@{environ.get('DB_HOST', 'localhost')}:"
    f"{int(environ.get('DB_PORT', '3306'))}/{environ.get('DB_NAME', 'dental_clinic_db')}?charset=utf8mb4"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
db = SQLAlchemy(app)
login = LoginManager(app)


# Nạp lệnh check-db sau khi db đã được khởi tạo.
from . import cli
