"""Kiểm tra báo cáo doanh thu khi tháng sai định dạng và khi lỗi cơ sở dữ liệu."""

from datetime import date
from secrets import token_hex
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from app.index import app, db
from app.models.account import Account


class RevenueReportTest(TestCase):
    url = "/manager/revenue"

    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        self.addCleanup(self.engine.dispose)
        self.enterContext(patch.dict(app.config, SECRET_KEY=token_hex(32)))
        self.enterContext(patch("app.index.clinic_date", return_value=date(2026, 12, 31)))
        self.use_engine(self.engine)
        with app.app_context():
            db.metadata.create_all(self.engine)
            db.session.add(Account(
                id="QL01", username="QL01", role="quan-ly",
                password_hash=token_hex(32), employee_id="QL01",
            ))
            db.session.commit()
        self.client = app.test_client()
        with self.client.session_transaction() as session:
            session["_user_id"] = "QL01"

    def use_engine(self, engine):
        with app.app_context():
            self.enterContext(patch.dict(db.engines, {None: engine}))

    def test_valid_and_default_month(self):
        for query, month in [("", "2026-12"), ("?thang=", "2026-12"),
                             ("?thang=2026-11", "2026-11"), ("?thang=2026-1", "2026-01")]:
            with self.subTest(query=query):
                response = self.client.get(self.url + query)
                html = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200)
                self.assertIn(f'name="thang" value="{month}"', html)
                self.assertNotIn("Tháng báo cáo không hợp lệ", html)

    def test_invalid_month_shows_message_and_current_month(self):
        for month in ("abc", "2026-13", "12-2026", "9999-12"):
            with self.subTest(month=month):
                response = self.client.get(self.url, query_string={"thang": month})
                html = response.get_data(as_text=True)
                self.assertEqual(response.status_code, 200)
                self.assertIn("Tháng báo cáo không hợp lệ", html)
                self.assertIn('name="thang" value="2026-12"', html)

    def assert_report_error(self):
        with self.assertLogs(app.logger, "ERROR"):
            response = self.client.get(self.url + "?thang=2026-11")
        html = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 503)
        self.assertIn("Không tải được báo cáo doanh thu", html)
        self.assertIn('href="/manager/revenue?thang=2026-11"', html)

    def test_lost_connection_then_recovery(self):
        # Cổng 1 không có MySQL, nên load_user gặp lỗi kết nối thật.
        offline = create_engine("mysql+pymysql://test@127.0.0.1:1/test")
        self.addCleanup(offline.dispose)
        self.use_engine(offline)
        self.assert_report_error()
        self.use_engine(self.engine)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_query_error_after_login_check(self):
        error = OperationalError("SELECT", {}, Exception("mất kết nối"))
        with patch("app.index.dao.load_revenue_invoices", side_effect=error):
            self.assert_report_error()
