"""Ngày làm việc của phòng khám dùng chung cho gọi khám và kê thuốc."""

from datetime import datetime, timedelta, timezone


def clinic_date():
    # Tính theo giờ Việt Nam kể cả khi máy chủ chạy theo UTC.
    return datetime.now(timezone(timedelta(hours=7))).date()
