"""app/extensions.py — Khai báo các đối tượng SQLAlchemy và Flask-Login dùng chung trong ứng dụng."""

from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login_my_user"
login_manager.login_message = None
