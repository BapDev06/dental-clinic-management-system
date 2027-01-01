"""Kiểm tra việc lưu thông tin bệnh nhân khi đặt lịch, dùng SQLite trong bộ nhớ."""

from datetime import date, timedelta
from secrets import token_hex
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError

from app.index import app, db
from app.models.account import Account
from app.models.appointments import Appointment, ClinicService, Doctor, Employee, Patient


class PatientContactTest(TestCase):
    url = "/patient/book-appointment"

    def setUp(self):
        # Mỗi lần thử có dữ liệu riêng. Không tạo bảng hoặc ghi dữ liệu vào MySQL.
        engine = create_engine("sqlite:///:memory:")
        self.addCleanup(engine.dispose)
        self.enterContext(patch.dict(app.config, TESTING=True, SECRET_KEY=token_hex(32)))
        with app.app_context():
            self.enterContext(patch.dict(db.engines, {None: engine}))
            db.metadata.create_all(engine)
            db.session.add_all([
                Patient(id="BN01", name="Test", email="old@example.com"),
                Account(id="TK01", username="test", role="benh-nhan", patient_id="BN01",
                        password_hash=token_hex(32)),
                Employee(id="BS01", name="Bác sĩ thử nghiệm"),
                Doctor(id="BS01"),
                ClinicService(id="DV01", name="Công khám", price=100000),
            ])
            db.session.commit()
        self.form = dict(
            fullname="Bệnh nhân thử nghiệm", phone="0000000000", address="Quận 1",
            email="new+test@example.com", doctor_id="BS01", service_ids="DV01",
            appointment_date=(date.today() + timedelta(days=2)).isoformat(),
            time_slot="10:00", save_info="1",
        )

    def patient_client(self):
        client = app.test_client()
        with client.session_transaction() as session:
            session["_user_id"] = "TK01"
        return client

    def test_saved_contact_in_new_session(self):
        self.patient_client().post(self.url, data=self.form)
        with app.app_context():
            patient = db.session.get(Patient, "BN01")
            self.assertEqual(patient.email, self.form["email"])
            self.assertEqual(patient.address, self.form["address"])
        html = self.patient_client().get(self.url).get_data(as_text=True)
        self.assertIn(self.form["email"], html)
        self.assertIn(self.form["address"], html)

    def test_unchecked_keeps_existing_profile(self):
        self.form.pop("save_info")
        self.patient_client().post(self.url, data=self.form)
        with app.app_context():
            self.assertEqual(Appointment.query.count(), 1)
            self.assertEqual(db.session.get(Patient, "BN01").email, "old@example.com")

    def test_busy_slot_keeps_input_without_changing_profile(self):
        client = self.patient_client()
        client.post(self.url, data=self.form)
        retry = dict(self.form, email="retry@example.com", address="Quận 3")
        html = client.post(self.url, data=retry).get_data(as_text=True)
        self.assertIn(retry["email"], html)
        self.assertIn(retry["address"], html)
        with app.app_context():
            self.assertEqual(Appointment.query.count(), 1)
            self.assertEqual(db.session.get(Patient, "BN01").email, self.form["email"])
        retry["time_slot"] = "11:00"
        client.post(self.url, data=retry)
        with app.app_context():
            self.assertEqual(Appointment.query.count(), 2)
            self.assertEqual(db.session.get(Patient, "BN01").email, retry["email"])

    def test_failed_commit_rolls_back_contact_and_appointment(self):
        with patch.object(db.session, "commit", side_effect=SQLAlchemyError()):
            html = self.patient_client().post(self.url, data=self.form).get_data(as_text=True)
        self.assertIn("Chưa thể lưu lịch khám", html)
        self.assertIn(self.form["email"], html)
        with app.app_context():
            self.assertEqual(Appointment.query.count(), 0)
            self.assertEqual(db.session.get(Patient, "BN01").email, "old@example.com")

    def test_email_too_long_does_not_create_appointment(self):
        self.form["email"] = "a" * 60 + "@" + "b" * 40 + ".vn"
        html = self.patient_client().post(self.url, data=self.form).get_data(as_text=True)
        self.assertIn("100 ký tự", html)
        with app.app_context():
            self.assertEqual(Appointment.query.count(), 0)
            self.assertEqual(db.session.get(Patient, "BN01").email, "old@example.com")
