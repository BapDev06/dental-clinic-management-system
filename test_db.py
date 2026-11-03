import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import URL, text


load_dotenv(Path(__file__).resolve().parent / ".env")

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

db = SQLAlchemy()
db.init_app(app)


if __name__ == "__main__":
    with app.app_context():
        database_name = db.session.execute(
            text("SELECT DATABASE()")
        ).scalar_one()

        tables = db.session.execute(
            text("SHOW TABLES")
        ).all()

        print("Kết nối MySQL thành công!")
        print(f"CSDL đang kết nối: {database_name}")
        print(f"Số bảng hiện có: {len(tables)}")