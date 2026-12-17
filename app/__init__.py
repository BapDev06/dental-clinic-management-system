"""app/__init__.py — Khởi tạo ứng dụng Flask, MySQL và Flask-Login dùng chung."""

from os import environ
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv
from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

# Web và lệnh nhập dữ liệu dùng chung .env ở thư mục gốc.
env_file = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(env_file, override=True, interpolate=False, encoding="utf-8-sig")

if "DB_PASSWORD" not in environ:
    raise RuntimeError(
        "Thiếu DB_PASSWORD. Nếu chưa có .env, hãy sao chép .env.example thành .env "
        "ở thư mục gốc dự án rồi cấu hình mật khẩu MySQL."
    )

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
