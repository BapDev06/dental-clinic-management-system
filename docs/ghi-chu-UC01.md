# UC01 – Mã lịch khi đặt nhiều dịch vụ

**Chờ nhóm thống nhất.** Chưa thay đổi cách đặt lịch hay dữ liệu cũ.

Trong `app/services/partient_appointment.py`, hàm `create_appointment()` đang tạo một dòng `lich_kham` cho mỗi dịch vụ. Ví dụ, một lần đặt năm dịch vụ chiếm LK131–LK135. Bác sĩ nhìn thấy LK131, nhưng lần đặt kế tiếp nhận LK136. Hàm `get_doctor_day_status()` cũng tính năm dòng này thành năm lượt khám.

Đề xuất để nhóm trao đổi

- Cấp một mã cho mỗi lần đặt. Lưu các dịch vụ đăng ký vào `chi_tiet_lich_kham` với khóa chính gồm `maLK` và `maDV`. Phân biệt với dịch vụ thực hiện trên phiếu điều trị.
- Tính giới hạn năm lịch mỗi bác sĩ mỗi ngày theo số lần hẹn. Kiểm tra cả trường hợp hai người cùng đặt một khung giờ.
- Thống nhất phương án chuyển dữ liệu, giữ liên kết với phiếu điều trị và thông báo. Cập nhật sơ đồ lớp, lược đồ CSDL, dữ liệu khởi tạo và các màn hình liên quan trước khi bỏ cách gom theo khung giờ.
