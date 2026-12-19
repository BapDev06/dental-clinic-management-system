"""Kiểm tra đơn vị, các ô số và việc lưu cả đơn trên SQLite tạm."""

from datetime import time, timedelta
from secrets import token_hex
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy import create_engine

from app.index import app, db
from app.models.account import Account
from app.models.appointments import Appointment, AppointmentDoctor, Doctor, Employee, Patient
from app.models.prescriptions import Medication, Prescription, PrescriptionDetail
from app.models.treatments import Treatment
from app.services.clinic import clinic_date
from app.services.prescription import DOSE_UNITS


class PrescriptionUnitTest(TestCase):
    url = "/doctor/appointments/LK01/prescription"

    def setUp(self):
        engine = create_engine("sqlite:///:memory:")
        self.addCleanup(engine.dispose)
        self.enterContext(patch.dict(app.config, TESTING=True, SECRET_KEY=token_hex(32)))
        with app.app_context():
            self.enterContext(patch.dict(db.engines, {None: engine}))
            db.metadata.create_all(engine)
            today = clinic_date()
            db.session.add_all([
                Patient(id="BN01", name="Bệnh nhân thử nghiệm"),
                Employee(id="BS01", name="Bác sĩ thử nghiệm"), Doctor(id="BS01"),
                Account(id="TK01", username="BS01", role="bac-si", employee_id="BS01",
                        password_hash=token_hex(32)),
                Appointment(id="LK01", patient_id="BN01", date=today, time=time(9), status="DA_KHAM"),
                AppointmentDoctor(appointment_id="LK01", doctor_id="BS01"),
                Treatment(id="DT01", appointment_id="LK01", doctor_id="BS01", diagnosis="X", plan="Y"),
            ])
            for code in ("T01", "T02"):
                db.session.add(Medication(id=code, name=code, allowed=True, price=1000,
                                          expires_on=today + timedelta(days=1)))
            db.session.commit()

        self.client = app.test_client()
        with self.client.session_transaction() as session:
            session["_user_id"] = "TK01"
        page = self.client.get(self.url)
        self.assertEqual(page.status_code, 200)
        self.html = page.get_data(as_text=True)
        with self.client.session_transaction() as session:
            self.form = dict(csrf_token=session["doctor_csrf_token"], medication_id="T01",
                             dose="1", days="2", quantity="2", dose_unit="viên/ngày")

    def test_initial_and_new_rows_have_same_choices(self):
        # Một ô ở dòng ban đầu, một ô trong mẫu dùng khi thêm dòng.
        self.assertEqual(self.html.count('<select name="dose_unit"'), 2)
        self.assertEqual(self.html.count('value="">Chọn đơn vị</option>'), 2)
        self.assertEqual(len(DOSE_UNITS), 8)
        for unit in DOSE_UNITS:
            self.assertEqual(self.html.count(f'<option value="{unit}">'), 2)

    def test_reject_free_text_even_on_direct_post(self):
        for unit in ("", "123", "abc", "2viên/ngày", "viên2/ngày", "viên//ngày", "lần / ngày"):
            with self.subTest(unit=unit):
                response = self.client.post(self.url, data=dict(self.form, dose_unit=unit))
                self.assertEqual(response.status_code, 400)
                self.assertIn("chọn đơn vị liều dùng", response.get_data(as_text=True))
        with app.app_context():
            self.assertEqual(Prescription.query.count(), 0)
            self.assertEqual(PrescriptionDetail.query.count(), 0)

    def test_numeric_fields_reject_invalid_direct_posts(self):
        fields = {"dose": "liều dùng", "days": "số ngày", "quantity": "số lượng cấp"}
        for field, label in fields.items():
            for value in ("", "0", "-1", "1.5", "1e2", "1_0", "+2", "１２", " 2 ", "2147483648", "9" * 5000):
                with self.subTest(field=field, value=value[:12]):
                    response = self.client.post(self.url, data={**self.form, field: value})
                    self.assertEqual(response.status_code, 400)
                    self.assertIn(f"Dòng 1: {label} phải là số nguyên dương", response.get_data(as_text=True))
        with app.app_context():
            self.assertEqual(Prescription.query.count(), 0)
            self.assertEqual(PrescriptionDetail.query.count(), 0)

    def test_numeric_fields_accept_positive_digits_in_mysql_range(self):
        form = dict(self.form, dose="1", days="002", quantity="2147483647")
        self.assertEqual(self.client.post(self.url, data=form).status_code, 303)
        with app.app_context():
            item = PrescriptionDetail.query.one()
            self.assertEqual((item.dose, item.days, item.quantity), (1, 2, 2_147_483_647))

    def test_invalid_second_row_preserves_input_and_allows_retry(self):
        form = dict(self.form, medication_id=["T01", "T02"], dose=["1", "2"],
                    days=["2", "3"], quantity=["2", "6"], instructions="Ghi chú thử nghiệm",
                    dose_unit=["gói/lần", "abc123"])
        response = self.client.post(self.url, data=form)
        self.assertEqual(response.status_code, 400)
        html = response.get_data(as_text=True)
        self.assertIn("Dòng 2", html)
        self.assertIn('value="gói/lần" selected', html)
        self.assertIn('value="T02" selected', html)
        self.assertIn(form["instructions"], html)
        with app.app_context():
            self.assertEqual(Prescription.query.count(), 0)
            self.assertEqual(PrescriptionDetail.query.count(), 0)

        form["dose_unit"][1] = "ml/ngày"
        self.assertEqual(self.client.post(self.url, data=form).status_code, 303)
        with app.app_context():
            self.assertEqual(Prescription.query.count(), 1)
            details = PrescriptionDetail.query.order_by(PrescriptionDetail.medication_id).all()
            self.assertEqual([item.dose_unit for item in details], form["dose_unit"])
