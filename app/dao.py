from werkzeug.security import check_password_hash

from .extensions import db
from .models.account import Account
from .models.appointments import Appointment, ClinicService, Doctor, Employee, Patient


def authenticate_account(username, password):
    account = db.session.scalar(db.select(Account).where(Account.username == username))
    if account:
        try:
            if check_password_hash(account.password_hash, password):
                return account
        except ValueError:
            return None
    return None


def load_doctor_name(doctor_id):
    query = db.select(Employee.name).join(Doctor).where(Doctor.id == doctor_id)
    return db.session.scalar(query)


def _doctor_appointment_query(doctor_id):
    return (
        db.select(
            Appointment.id.label("code"),
            Patient.name.label("patient_name"),
            Appointment.date.label("date"),
            Appointment.time.label("time"),
            Appointment.status.label("status"),
            ClinicService.name.label("service_name"),
        )
        .select_from(Appointment)
        .join(Patient)
        .join(ClinicService)
        .where(Appointment.doctor_id == doctor_id)
    )


def load_waiting_appointments(doctor_id):
    query = (
        _doctor_appointment_query(doctor_id)
        .where(Appointment.status == "CHO_KHAM")
        .order_by(Appointment.date, Appointment.time, Appointment.id)
    )
    return db.session.execute(query).mappings().all()


def load_in_progress_appointments(doctor_id):
    query = (
        _doctor_appointment_query(doctor_id)
        .where(Appointment.status == "DANG_KHAM")
        .order_by(Appointment.date, Appointment.time, Appointment.id)
    )
    return db.session.execute(query).mappings().all()


def load_doctor_appointment(doctor_id, appointment_id):
    query = _doctor_appointment_query(doctor_id).where(Appointment.id == appointment_id)
    return db.session.execute(query).mappings().one_or_none()


def start_appointment(doctor_id, appointment_id):
    query = (
        db.select(Appointment)
        .where(Appointment.id == appointment_id, Appointment.doctor_id == doctor_id)
        .with_for_update()
    )
    appointment = db.session.scalar(query)
    if appointment is None:
        return None
    if appointment.status != "CHO_KHAM":
        return appointment.status

    appointment.status = "DANG_KHAM"
    db.session.commit()
    return "DANG_KHAM"
