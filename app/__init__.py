import os
from pathlib import Path

import click
from dotenv import load_dotenv
from flask import Flask
from sqlalchemy import URL, text

from .extensions import db
from .routes.auth import auth


def create_app():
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

    db.init_app(app)
    app.register_blueprint(auth)

    @app.cli.command("check-db")
    def check_db():
        result = db.session.execute(text("SELECT 1")).scalar_one()
        click.echo(f"Kết nối MySQL thành công: {result}")

    return app
