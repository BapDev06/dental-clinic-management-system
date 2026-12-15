"""Kiểm tra danh mục và lưu phiếu kê thuốc cho phiếu điều trị đã hoàn tất."""

from datetime import datetime, timedelta, timezone

from .. import dao
from .. import db
from ..models.prescriptions import Prescription, PrescriptionDetail


class PrescriptionFormError(ValueError):
    """Dữ liệu đơn thuốc cần sửa trước khi lưu."""


def clinic_date():
    """Dùng ngày của phòng khám ở Việt Nam để kiểm tra hạn sử dụng."""
    return datetime.now(timezone(timedelta(hours=7))).date()


def medication_rejection(medication, on_date):
    if not medication.allowed:
        return "Không được phép kê"
    if medication.expires_on is None:
        return "Chưa có hạn sử dụng"
    if medication.expires_on < on_date:
        return "Đã hết hạn"
    return None


def positive_int(value, label, row_number):
    try:
        amount = int(value)
    except ValueError:
        amount = 0
    # Giữ giá trị trong phạm vi của cột INT có dấu trong MySQL.
    if not 1 <= amount <= 2_147_483_647:
        raise PrescriptionFormError(f"Dòng {row_number}: {label} phải là số nguyên dương hợp lệ.")
    return amount


def save_prescription(doctor_id, appointment_id, rows, instructions):
    # 1. Khóa lịch của đúng bác sĩ để hai yêu cầu cùng ca không thể tạo hai đơn.
    appointment, _ = dao.lock_doctor_visit(doctor_id, appointment_id)
    if appointment is None:
        return "NOT_FOUND"
    if appointment.status != "DA_KHAM":
        return "NOT_COMPLETED"
    treatment = dao.load_doctor_treatment(doctor_id, appointment.id, for_update=True)
    if treatment is None:
        return "NOT_FOUND"
    existing = dao.load_prescription(treatment.id, for_update=True)
    if existing is not None:
        return "SAVED" if existing.doctor_id == doctor_id else "NOT_FOUND"

    # 2. Bỏ dòng hoàn toàn trống và đọc danh mục mới nhất theo các mã đã gửi.
    rows = [row for row in rows if any(row.values())]
    if not rows:
        raise PrescriptionFormError("Vui lòng thêm ít nhất một thuốc vào đơn.")
    if len(instructions.encode("utf-8")) > 65_535:
        raise PrescriptionFormError("Lời dặn vượt quá độ dài cho phép.")
    medication_ids = {row["medication_id"] for row in rows if row["medication_id"]}
    medications = {item.id: item for item in dao.load_medications(medication_ids, for_update=True)}
    today = clinic_date()

    # 3. Kiểm tra toàn bộ dòng trước khi ghi. Mỗi thuốc chỉ xuất hiện một lần.
    seen = set()
    details = []
    for number, row in enumerate(rows, start=1):
        medication_id = row["medication_id"]
        medication = medications.get(medication_id)
        if medication is None:
            raise PrescriptionFormError(f"Dòng {number}: vui lòng chọn thuốc trong danh mục.")
        reason = medication_rejection(medication, today)
        if reason:
            raise PrescriptionFormError(f"Dòng {number} ({medication.name}): {reason.lower()}.")
        if medication_id in seen:
            raise PrescriptionFormError(f"Dòng {number}: {medication.name} đã có trong đơn.")
        if not row["dose_unit"] or len(row["dose_unit"]) > 30:
            raise PrescriptionFormError(f"Dòng {number}: nhập đơn vị liều dùng tối đa 30 ký tự.")
        seen.add(medication_id)
        details.append(PrescriptionDetail(
            medication_id=medication_id,
            dose=positive_int(row["dose"], "liều dùng", number),
            dose_unit=row["dose_unit"],
            days=positive_int(row["days"], "số ngày", number),
            quantity=positive_int(row["quantity"], "số lượng cấp", number),
            unit_price=medication.price,
        ))

    # 4. Chỉ cấp mã KT tiếp theo sau khi kiểm tra xong tất cả thuốc.
    prescription = dao.insert_numbered_form(
        Prescription, "KT", prescribed_on=today, instructions=instructions or None,
        treatment_id=treatment.id, doctor_id=doctor_id,
    )
    if prescription is None:
        raise PrescriptionFormError("Mã phiếu kê thuốc tiếp theo vượt quá độ dài cho phép trong cơ sở dữ liệu.")

    # 5. Gắn đúng mã phiếu cho từng dòng thuốc và lưu cả đơn trong cùng giao dịch.
    for detail in details:
        detail.prescription_id = prescription.id
    db.session.add_all(details)
    db.session.commit()
    return "SAVED"
