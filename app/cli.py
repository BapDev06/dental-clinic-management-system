"""Khai báo lệnh Flask CLI để kiểm tra kết nối cơ sở dữ liệu."""

import click
from sqlalchemy import text

from . import app, db


@app.cli.command("check-db")
def check_db():
    result = db.session.execute(text("SELECT 1")).scalar_one()
    click.echo(f"Kết nối MySQL thành công: {result}")
