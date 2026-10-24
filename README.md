# Hệ thống quản lý phòng khám nha khoa

**Dental Clinic Management System** · Đề tài 8 · Môn Công nghệ phần mềm

Website hỗ trợ đặt lịch khám, ghi nhận điều trị, kê thuốc, lập hóa đơn và báo cáo doanh thu cho phòng khám nha khoa. Hệ thống được xây dựng bằng **Python Flask** và **MySQL** theo yêu cầu học phần.

## Thành viên nhóm

| Họ và tên        | MSSV       | Phụ trách                                                                                         |
| ---------------- | ---------- | ------------------------------------------------------------------------------------------------- |
| Ngô Nhật Tuấn    | 2451052277 | Điều phối, quản lý yêu cầu và tích hợp; đăng nhập, phân quyền; đặt lịch khám và quản lý bệnh nhân |
| Lương Thanh Tuấn | 2451052276 | Phiếu điều trị, chỉ định dịch vụ và kê thuốc; danh mục dịch vụ, thuốc theo phạm vi đã thống nhất  |
| Lê Nhân Nghĩa    | 2451052165 | Hóa đơn, thanh toán và báo cáo doanh thu; biểu đồ và tổng hợp kết quả kiểm thử                    |

- **Giảng viên hướng dẫn:** ThS. Nguyễn Trung Hậu.
- **Lớp / học kỳ:** DH24IT01 / Học kỳ 1 2026 - 2027.

## Công nghệ

- **Backend:** Python, Flask.
- **Cơ sở dữ liệu:** MySQL.
- **Frontend dự kiến:** HTML, CSS, JavaScript.
- **Quản lý mã nguồn:** Git, GitHub.

Các phiên bản và thư viện bổ sung sẽ được cập nhật khi nhóm thống nhất môi trường phát triển.

## Chức năng chính

| Chức năng              | Nội dung theo đề bài                                                                                |
| ---------------------- | --------------------------------------------------------------------------------------------------- |
| Đặt lịch khám          | Đặt trực tuyến hoặc tại quầy, chọn bác sĩ và khung giờ; tối đa 5 lịch/bác sĩ/ngày, không trùng giờ. |
| Lập phiếu điều trị     | Ghi chẩn đoán, hướng điều trị và các dịch vụ được chỉ định với đơn giá chuẩn.                       |
| Kê thuốc               | Ghi thuốc, liều dùng, đơn vị và số ngày; không kê thuốc quá hạn hoặc ngoài danh mục được phép.      |
| Lập hóa đơn thanh toán | Tổng hợp tiền dịch vụ, tiền thuốc, VAT 10% và tổng thanh toán.                                      |
| Báo cáo doanh thu      | Xem doanh thu theo ngày hoặc bác sĩ; lọc theo tháng hoặc bác sĩ và hiển thị biểu đồ cột.            |

**Vai trò dự kiến:** Bệnh nhân, Bác sĩ, Thu ngân và Quản lý. Phạm vi quyền chi tiết và các chức năng hỗ trợ được ghi trong tài liệu phân tích yêu cầu.

## Trạng thái thực hiện

Dự án đang ở giai đoạn **phân tích yêu cầu và thiết kế hệ thống**. Danh sách chức năng phía trên là phạm vi cần phát triển, chưa phải các chức năng đã hoàn thành.

- [x] Tạo repository GitHub và tài liệu làm việc chung.
- [ ] Hoàn thiện yêu cầu, quy định nghiệp vụ và các điểm cần xác nhận.
- [ ] Hoàn thiện Use Case và đặc tả 4 nghiệp vụ quan trọng.
- [ ] Vẽ Sequence Diagram và Activity Diagram.
- [ ] Thiết kế sơ đồ lớp và chuyển thành CSDL quan hệ.
- [ ] Thiết kế mockup và xử lý cho các màn hình chính.
- [ ] Phát triển website Flask kết nối MySQL.
- [ ] Kiểm thử, hoàn thiện báo cáo và chuẩn bị demo.

Nhóm cập nhật checklist khi hoàn thành và kiểm tra từng sản phẩm.

## Tài liệu dự án

Tài liệu phân tích, sơ đồ và thiết kế được lưu trong thư mục [`docs/`](docs/).

- [Phân tích yêu cầu](docs/phan-tich-yeu-cau.docx): phạm vi, vai trò, yêu cầu chức năng, quy định nghiệp vụ và các vấn đề cần xác nhận.
- Các tài liệu Use Case, Sequence, Activity, sơ đồ lớp, CSDL, mockup và kiểm thử sẽ được bổ sung trong quá trình thực hiện.

Liên kết phân tích yêu cầu sử dụng tên tệp `phan-tich-yeu-cau.docx`; nhóm cần lưu đúng tên hoặc điều chỉnh liên kết theo tệp thực tế. Khi có thay đổi yêu cầu, cập nhật tài liệu chi tiết và chỉ sửa README nếu ảnh hưởng đến thông tin tổng quan.

## Cài đặt và chạy

Lấy mã nguồn nếu chưa clone dự án:

```bash
git clone https://github.com/BapDev06/dental-clinic-management-system.git
cd dental-clinic-management-system
```

**Hướng dẫn chạy ứng dụng đang được cập nhật.** Sau khi có source chạy được, nhóm sẽ bổ sung phiên bản môi trường, cách cài thư viện, cấu hình MySQL, tạo dữ liệu mẫu và lệnh khởi chạy đã được kiểm tra.

## Làm việc nhóm

- Đồng bộ nhánh trước khi bắt đầu; commit hoặc xử lý các thay đổi hiện có trước khi pull.
- Ưu tiên nhánh riêng cho từng công việc và Pull Request để kiểm tra trước khi gộp vào nhánh chung.
- Viết commit rõ nội dung, ví dụ: `docs: update requirements`, `feat: add appointment booking`, `fix: prevent duplicate appointments`.
- Không commit mật khẩu, khóa API, tệp `.env` chứa thông tin bí mật hoặc thư mục môi trường ảo.

---

Dự án phục vụ học tập. Yêu cầu đề bài và hướng dẫn của giảng viên là căn cứ triển khai.
