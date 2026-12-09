"""Kiểm tra và lưu phiếu điều trị, chi tiết dịch vụ và trạng thái lịch khám."""
"""Code by: Ngo Nhat Tuan"""

from sqlalchemy.exc import IntegrityError

from .. import dao
from ..extensions import db
from ..models.treatments import Treatment, TreatmentDetail


CONSULTATION_SERVICE_ID = "DV01"
MYSQL_TEXT_LIMIT = 65_535


class TreatmentFormError(ValueError):
    """Dữ liệu hoặc danh mục dịch vụ cần sửa trước khi lưu."""


def insert_numbered_treatment(appointment_id, doctor_id, diagnosis, plan, notes):
    # Chọn mã trống đầu tiên trong dải DT01–DT99. Các mã phiếu cũ vẫn được giữ nguyên.
    occupied = {code.upper() for code in db.session.scalars(db.select(Treatment.id))}
    for number in range(1, 100):
        code = f"DT{number:02d}"
        if code in occupied:
            continue

        treatment = Treatment(
            id=code, diagnosis=diagnosis, plan=plan, notes=notes or None,
            appointment_id=appointment_id, doctor_id=doctor_id,
        )
        try:
            # Điểm lưu cho phép thử lại khi một ca khác vừa dùng cùng mã.
            with db.session.begin_nested():
                db.session.add(treatment)
                db.session.flush()
        except IntegrityError:
            # Dùng truy vấn có khóa để thấy mã vừa được giao dịch khác ghi.
            conflicting_code = db.session.scalar(
                db.select(Treatment.id).where(Treatment.id == code).with_for_update()
            )
            if conflicting_code is None:
                raise
            continue
        return treatment

    raise TreatmentFormError("Đã dùng hết mã phiếu từ DT01 đến DT99.")


def complete_treatment(doctor_id, appointment_id, diagnosis, plan, notes, service_ids):
    # 1. Kiểm tra quyền và trạng thái sau khi khóa lịch, để hai yêu cầu không cùng tạo phiếu.
    appointment = dao.lock_doctor_appointment(doctor_id, appointment_id)
    if appointment is None:
        return None
    if appointment.status != "DANG_KHAM":
        return appointment.status

    # 2. Kiểm tra nội dung bắt buộc và giới hạn theo kiểu TEXT của MySQL.
    if not diagnosis or not plan:
        raise TreatmentFormError("Vui lòng nhập chẩn đoán và hướng điều trị.")
    if any(len(value.encode("utf-8")) > MYSQL_TEXT_LIMIT for value in (diagnosis, plan, notes)):
        raise TreatmentFormError("Nội dung phiếu vượt quá độ dài cho phép.")

    # 3. Gộp mã trùng và luôn tính DV01 một lần. Đọc đơn giá từ danh mục trong MySQL.
    required_ids = {CONSULTATION_SERVICE_ID, *service_ids}
    services = dao.load_clinic_services(required_ids)
    available_ids = {service.id for service in services}
    if CONSULTATION_SERVICE_ID not in available_ids:
        raise TreatmentFormError("Danh mục dịch vụ chưa có Công khám (DV01).")
    if available_ids != required_ids:
        raise TreatmentFormError("Có dịch vụ không còn trong danh mục. Vui lòng chọn lại.")

    # 4. Tạo phiếu cha với mã DTXX rồi ghi từng dịch vụ kèm đơn giá hiện tại.
    treatment = insert_numbered_treatment(appointment.id, doctor_id, diagnosis, plan, notes)
    db.session.add_all([
        TreatmentDetail(
            treatment_id=treatment.id, service_id=service.id, quantity=1, unit_price=service.price
        )
        for service in services
    ])

    # 5. Ghi chi tiết và trạng thái cùng giao dịch. Route sẽ rollback nếu commit thất bại.
    appointment.status = "DA_KHAM"
    db.session.commit()
    return "DA_KHAM"
