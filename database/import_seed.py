"""Nhập dữ liệu SQL vào schema demo trống bằng python -m database.import_seed."""

from getpass import getpass
from pathlib import Path

from pymysql.constants import CLIENT
from pymysql.err import MySQLError
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import generate_password_hash

from app import app, db


def import_seed(connection, password_hash):
    # Kiểm tra dữ liệu hiện có trước khi ghi bất kỳ bản ghi mẫu nào.
    tables = inspect(connection).get_table_names()
    if not tables:
        raise ValueError("Chưa có bảng. Hãy tạo schema bằng database/schema_nha_khoa.sql trước.")
    for table in tables:
        quoted_table = connection.dialect.identifier_preparer.quote(table)
        if connection.exec_driver_sql(f"SELECT 1 FROM {quoted_table} LIMIT 1").first():
            raise ValueError(f"Bảng {table} đã có dữ liệu. Hãy dùng một database demo trống.")

    # Truyền bản băm vào phiên MySQL và đọc hết kết quả để phát hiện lỗi ở mọi câu INSERT.
    sql = Path(__file__).with_name("seed_nha_khoa.sql").read_text(encoding="utf-8")
    with connection.connection.cursor() as cursor:
        cursor.execute("SET @seed_password_hash = %s", (password_hash,))
        cursor.execute(sql)
        while cursor.nextset():
            pass


def main():
    password = getpass("Mật khẩu chung cho các tài khoản demo: ")
    if not password:
        raise SystemExit("Vui lòng nhập mật khẩu cho bộ tài khoản demo.")

    with app.app_context():
        engine = create_engine(db.engine.url, connect_args={"client_flag": CLIENT.MULTI_STATEMENTS})
    try:
        # Chỉ commit khi tất cả câu INSERT đều chạy thành công.
        with engine.begin() as connection:
            import_seed(connection, generate_password_hash(password))
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except (MySQLError, SQLAlchemyError):
        raise SystemExit("Không nhập được dữ liệu demo. Hãy kiểm tra kết nối và schema MySQL.") from None
    finally:
        engine.dispose()

    print(f"Đã nhập dữ liệu demo vào {engine.url.database}.")


if __name__ == "__main__":
    main()
