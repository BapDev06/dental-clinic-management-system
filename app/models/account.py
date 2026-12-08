from flask_login import UserMixin

from ..extensions import db, login_manager


class Account(UserMixin, db.Model):
    __tablename__ = "tai_khoan"

    id = db.Column("maTK", db.String(20), primary_key=True)
    username = db.Column("tenTK", db.String(50), nullable=False, unique=True)
    password_hash = db.Column("matKhau", db.String(255), nullable=False)
    role = db.Column("vaiTro", db.String(30), nullable=False)
    employee_id = db.Column("maNV", db.String(20))

    @property
    def is_doctor(self):
        return self.role.strip().lower().replace("_", "-") == "bac-si"


@login_manager.user_loader
def load_account(account_id):
    return db.session.get(Account, account_id)
