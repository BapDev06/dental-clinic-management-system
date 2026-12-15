"""Kiểm tra và lưu phiếu điều trị, chi tiết dịch vụ và trạng thái lịch khám."""
"""Ngo Nhat Tuan"""

from .. import dao
from .. import db
from ..models.treatments import Treatment, TreatmentDetail


CONSULTATION_SERVICE_ID = "DV01"
MYSQL_TEXT_LIMIT = 65_535


class TreatmentFormError(ValueError):
    """Dữ liệu hoặc danh mục dịch vụ cần sửa trước khi lưu."""


def insert_numbered_treatment(appointment_id, doctor_id, diagnosis, plan, notes):
    treatment = dao.insert_numbered_form(
        Treatment, "DT", diagnosis=diagnosis, plan=plan, notes=notes or None,
        appointment_id=appointment_id, doctor_id=doctor_id,
    )
    if treatment is None:
        raise TreatmentFormError("Mã phiếu điều trị tiếp theo vượt quá độ dài cho phép trong cơ sở dữ liệu.")
    return treatment


def complete_treatment(doctor_id, appointment_id, diagnosis, plan, notes, service_ids):
    # 1. Kiểm tra quyền và trạng thái sau khi khóa lịch, để hai yêu cầu không cùng tạo phiếu.
    appointment, visit_rows = dao.lock_doctor_visit(doctor_id, appointment_id)
    if appointment is None:
        return None
    if not visit_rows:
        return "VISIT_CONFLICT"
    if not any(row.status == "DANG_KHAM" for row in visit_rows):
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

    # 4. Cấp mã DT tiếp theo rồi ghi từng dịch vụ kèm đơn giá hiện tại.
    treatment = insert_numbered_treatment(appointment.id, doctor_id, diagnosis, plan, notes)
    db.session.add_all([
        TreatmentDetail(
            treatment_id=treatment.id, service_id=service.id, quantity=1, unit_price=service.price
        )
        for service in services
    ])

    # 5. Ghi chi tiết và trạng thái cùng giao dịch. Route sẽ rollback nếu commit thất bại.
    for row in visit_rows:
        row.status = "DA_KHAM"
    db.session.commit()
    return "DA_KHAM"
