"""Tạo database demo và nhập dữ liệu bằng python -m database.import_seed."""

import re
from getpass import getpass
from pathlib import Path

from pymysql.constants import CLIENT
from pymysql.err import MySQLError
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from werkzeug.security import generate_password_hash

from app import app, db

# Tạo database nếu chưa có, nhập dữ liệu demo từ seed_nha_khoa.sql.
def create_database_if_missing(engine):
    try:
        with engine.connect():
            return
    except OperationalError as error:
        if error.orig.args[0] != 1049:  # MySQL chưa có database được cấu hình.
            raise

    server = create_engine(engine.url.set(database=""), isolation_level="AUTOCOMMIT")
    try:
        with server.connect() as connection:
            name = connection.dialect.identifier_preparer.quote(engine.url.database)
            connection.exec_driver_sql(
                f"CREATE DATABASE IF NOT EXISTS {name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
    finally:
        server.dispose()


def execute_script(cursor, sql):
    cursor.execute(sql)
    while cursor.nextset():
        pass

# Đọc schema_nha_khoa.sql và seed_nha_khoa.sql, tạo bảng nếu chưa có, nhập dữ liệu demo vào database.
def import_seed(connection, password_hash):
    # Kiểm tra dữ liệu hiện có trước khi ghi bất kỳ bản ghi mẫu nào.
    tables = set(inspect(connection).get_table_names())
    for table in tables:
        quoted_table = connection.dialect.identifier_preparer.quote(table)
        if connection.exec_driver_sql(f"SELECT 1 FROM {quoted_table} LIMIT 1").first():
            raise ValueError(f"Bảng {table} đã có dữ liệu. Hãy dùng một database demo trống.")

    schema = Path(__file__).with_name("schema_nha_khoa.sql").read_text(encoding="utf-8")
    _, _, table_sql = schema.partition("USE dental_clinic_db;")
    required = set(re.findall(r"^CREATE TABLE (\w+)\s*\(", table_sql, re.MULTILINE))
    if not required:
        raise ValueError("Không tìm thấy định nghĩa bảng trong schema_nha_khoa.sql.")

    seed_sql = Path(__file__).with_name("seed_nha_khoa.sql").read_text(encoding="utf-8")
    # Tránh chuyển sang database khác sau khi vừa kiểm tra database đích còn trống.
    if any(re.search(r"(?im)(?:^|;)\s*USE\b", sql) for sql in (table_sql, seed_sql)):
        raise ValueError("Script nhập dữ liệu không được đổi database bằng USE. Hãy chọn DB_NAME.")

    with connection.connection.cursor() as cursor:
        # Dùng database của kết nối. Bỏ qua các bảng đã được tạo ở lần cài trước.
        if not required.issubset(tables):
            create_tables = table_sql.replace("CREATE TABLE ", "CREATE TABLE IF NOT EXISTS ")
            execute_script(cursor, create_tables)

        # Truyền bản băm vào phiên MySQL rồi kiểm tra kết quả của mọi câu INSERT.
        cursor.execute("SET @seed_password_hash = %s", (password_hash,))
        execute_script(cursor, seed_sql)

        # Nếu một dòng SQL bỏ qua bản băm, hủy cả giao dịch nhập dữ liệu.
        cursor.execute("SELECT COUNT(*), SUM(BINARY matKhau = BINARY %s) FROM tai_khoan", (password_hash,))
        total, matched = cursor.fetchone()
        if not total or matched != total:
            raise ValueError("Hãy kiểm tra @seed_password_hash của các tài khoản trong seed_nha_khoa.sql.")


# Nhận mật khẩu demo khi mình nhập và băm bằng generate_password_hash()
def main():
    with app.app_context():
        engine = create_engine(db.engine.url, connect_args={"client_flag": CLIENT.MULTI_STATEMENTS})
    try:
        password = getpass(f"Mật khẩu cho các tài khoản demo trong {engine.url.database}: ")
        if not password:
            raise ValueError("Vui lòng nhập mật khẩu cho bộ tài khoản demo.")
        create_database_if_missing(engine)
        # Chỉ commit khi tất cả câu INSERT đều chạy thành công.
        with engine.begin() as connection:
            import_seed(connection, generate_password_hash(password))
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except (MySQLError, SQLAlchemyError) as error:
        cause = getattr(error, "orig", error)
        code = cause.args[0] if cause.args and isinstance(cause.args[0], int) else None
        detail = f" (lỗi MySQL {code})" if code else ""
        raise SystemExit(f"Không nhập được dữ liệu demo{detail}. Kiểm tra kết nối, quyền và schema MySQL.") from None
    finally:
        engine.dispose()

    print(f"Đã nhập dữ liệu demo vào {engine.url.database}.")


if __name__ == "__main__":
    main()
