"""app/__init__.py — Khởi tạo ứng dụng Flask, MySQL và Flask-Login dùng chung."""

import os
from pathlib import Path

import click
from dotenv import load_dotenv
from flask import Flask
from sqlalchemy import URL, text

from .extensions import db, login_manager


project_root = Path(__file__).resolve().parent.parent
load_dotenv(project_root / ".env")

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = URL.create(
    drivername="mysql+pymysql",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"],
    query={"charset": "utf8mb4"},
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

db.init_app(app)
login_manager.init_app(app)


@app.cli.command("check-db")
def check_db():
    result = db.session.execute(text("SELECT 1")).scalar_one()
    click.echo(f"Kết nối MySQL thành công: {result}")


def create_app():
    """Trả về ứng dụng dùng chung cho script hiện gọi create_app()."""
    return app


# index import app ở trên để khai báo route, nên nạp sau khi đã tạo và cấu hình app.
from . import index
