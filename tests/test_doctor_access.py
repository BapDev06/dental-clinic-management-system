"""Kiểm tra điều kiện gọi khám và trang lỗi theo vai trò trên dữ liệu tạm."""

from datetime import time, timedelta
from secrets import token_hex
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy import create_engine

from app.index import app, db
from app.models.account import Account
from app.models.appointments import Appointment, AppointmentDoctor, Doctor, Employee, Patient
from app.services.clinic import clinic_date


class DoctorAccessTest(TestCase):
    queue = "/doctor/appointments"
    call = queue + "/LK01/call"

    def setUp(self):
        engine = create_engine("sqlite:///:memory:")
        self.addCleanup(engine.dispose)
        self.enterContext(patch.dict(app.config, TESTING=True, SECRET_KEY=token_hex(32)))
        with app.app_context():
            self.enterContext(patch.dict(db.engines, {None: engine}))
            db.metadata.create_all(engine)
            db.session.add_all([
                Patient(id="BN01", name="Bệnh nhân thử nghiệm"),
                Employee(id="BS01", name="Bác sĩ thử nghiệm"), Doctor(id="BS01"),
                Employee(id="BS02", name="Bác sĩ khác"), Doctor(id="BS02"),
                Appointment(id="LK01", patient_id="BN01", date=clinic_date(),
                            time=time(10), status="CHO_KHAM"),
                AppointmentDoctor(appointment_id="LK01", doctor_id="BS01"),
            ])
            for code, role in [("BS01", "bac-si"), ("BS02", "bac-si"), ("BN01", "benh-nhan"),
                               ("TN01", "thu-ngan"), ("QL01", "quan-ly")]:
                db.session.add(Account(
                    id=code, username=code, role=role, password_hash=token_hex(32),
                    patient_id=code if code == "BN01" else None,
                    employee_id=None if code == "BN01" else code,
                ))
            db.session.commit()

    def login(self, account_id):
        client = app.test_client()
        with client.session_transaction() as session:
            session["_user_id"] = account_id
        return client

    def post_call(self, doctor):
        with doctor.session_transaction() as session:
            token = session["doctor_csrf_token"]
        return doctor.post(self.call, data={"csrf_token": token})

    def test_block_missing_reception_on_screen_and_post(self):
        doctor = self.login("BS01")
        html = doctor.get(self.queue).get_data(as_text=True)
        self.assertIn("Chưa có thông tin tiếp nhận của thu ngân.", html)
        self.assertNotIn(self.call, html)
        self.assertEqual(self.post_call(doctor).status_code, 409)
        with app.app_context():
            self.assertEqual(db.session.get(Appointment, "LK01").status, "CHO_KHAM")

    def test_approval_is_not_reception_and_call_is_not_repeatable(self):
        with app.app_context():
            visit = db.session.get(Appointment, "LK01")
            visit.status = "DA_XAC_NHAN"
            visit.cashier_id = "TN01"
            db.session.commit()
        doctor = self.login("BS01")
        self.assertNotIn("LK01", doctor.get(self.queue).get_data(as_text=True))
        self.assertEqual(self.post_call(doctor).status_code, 409)
        cashier = self.login("TN01")
        cashier.get("/cashier/appointments")
        with cashier.session_transaction() as session:
            token = session["reception_csrf_token"]
        cashier.post("/cashier/appointments", data={
            "ma_lich": "LK01", "thao_tac": "tiep_nhan", "csrf_token": token,
        })
        self.assertIn(self.call, doctor.get(self.queue).get_data(as_text=True))
        self.assertEqual(self.post_call(doctor).status_code, 303)
        self.assertEqual(self.post_call(doctor).status_code, 409)
        with app.app_context():
            self.assertEqual(db.session.get(Appointment, "LK01").status, "DANG_KHAM")

    def test_wrong_date_remains_blocked(self):
        doctor = self.login("BS01")
        for days in (-1, 1):
            with self.subTest(days=days), app.app_context():
                visit = db.session.get(Appointment, "LK01")
                visit.date = clinic_date() + timedelta(days=days)
                visit.cashier_id = "TN01"
                db.session.commit()
                self.assertNotIn(self.call, doctor.get(self.queue).get_data(as_text=True))
                self.assertEqual(self.post_call(doctor).status_code, 409)

    def test_error_pages_by_role(self):
        for user, path, code, home in [
            ("BN01", self.queue, 403, "/patient/book-appointment"),
            ("TN01", self.queue, 403, "/cashier/appointments"),
            ("QL01", self.queue, 403, "/manager/revenue"),
            ("BS01", "/patient/book-appointment", 403, self.queue),
            ("BS02", self.queue + "/LK01/prescription", 404, self.queue),
            ("BS02", self.queue + "/LK01/treatment", 404, self.queue),
        ]:
            with self.subTest(user=user, path=path):
                response = self.login(user).get(path)
                self.assertEqual(response.status_code, code)
                html = response.get_data(as_text=True)
                self.assertIn(f"Lỗi {code}", html)
                self.assertIn(f'href="{home}">Quay lại', html)
                self.assertNotIn("Bệnh nhân thử nghiệm", html)

    def test_unknown_url_before_login(self):
        response = app.test_client().get("/trang-khong-ton-tai")
        self.assertEqual(response.status_code, 404)
        self.assertIn('href="/login">Quay lại', response.get_data(as_text=True))
