# Hệ thống quản lý phòng khám nha khoa

**Dental Clinic Management System** · Đề tài 8 · Môn Công nghệ phần mềm

Website hỗ trợ đặt lịch khám, ghi nhận điều trị, kê thuốc, lập hóa đơn và báo cáo doanh thu. Dự án sử dụng **Python Flask và MySQL** theo yêu cầu học phần.

## Thành viên nhóm

| Họ và tên | MSSV | Phụ trách chính |
| --- | --- | --- |
| Ngô Nhật Tuấn | 2451052277 | Điều phối, nền tảng Flask, tài khoản và phân quyền, danh mục dịch vụ, báo cáo doanh thu và tích hợp |
| Lương Thanh Tuấn | 2451052276 | Bệnh nhân, thông tin bác sĩ, đặt lịch, hóa đơn và thanh toán |
| Lê Nhân Nghĩa | 2451052165 | Phiếu điều trị, chỉ định dịch vụ, danh mục thuốc và kê thuốc |

Mỗi thành viên phụ trách phân tích, thiết kế, lập trình, kiểm thử và viết tài liệu phần mình.

- **Giảng viên hướng dẫn:** ThS. Nguyễn Trung Hậu.
- **Lớp / học kỳ:** DH24IT01 / Học kỳ 1 2026–2027.

## Công nghệ

- **Backend:** Python, Flask, Flask-SQLAlchemy.
- **Cơ sở dữ liệu:** MySQL, kết nối qua PyMySQL.
- **Frontend dự kiến:** HTML, CSS, JavaScript.
- **Quản lý mã nguồn:** Git, GitHub.

Các phiên bản thư viện được ghi trong [`requirements.txt`](requirements.txt).

## Phạm vi chức năng

| Chức năng | Nội dung |
| --- | --- |
| Đặt lịch khám | Đặt trực tuyến hoặc tại quầy; chọn bác sĩ, thời gian và dịch vụ; kiểm tra trùng giờ và giới hạn 5 lịch/bác sĩ/ngày. |
| Lập phiếu điều trị | Ghi chẩn đoán, hướng điều trị và các dịch vụ thực hiện. |
| Kê thuốc | Ghi thuốc, liều dùng, đơn vị và số ngày; kiểm tra hạn sử dụng và danh mục được phép. |
| Hóa đơn và thanh toán | Tổng hợp tiền dịch vụ, thuốc, VAT 10% theo đề bài và tổng thanh toán. |
| Báo cáo doanh thu | Thống kê theo ngày hoặc bác sĩ; lọc tháng/bác sĩ và hiển thị biểu đồ cột. |

**Vai trò:** Bệnh nhân, Bác sĩ, Thu ngân và Quản lý. Quyền chi tiết và quy định nghiệp vụ được quản lý trong tài liệu phân tích yêu cầu.

## Tiến độ

Nhóm đang phân tích, thiết kế và chuẩn bị nền tảng ứng dụng. Danh sách chức năng trên là phạm vi phát triển, chưa phải các chức năng đã hoàn thành.

- [x] Tạo repository và tài liệu làm việc chung.
- [x] Khởi tạo khung Flask, tạo CSDL trống và kiểm tra kết nối MySQL trên máy Nhật Tuấn.
- [ ] Xác nhận môi trường chạy được trên cả ba máy.
- [ ] Chốt yêu cầu, quy định nghiệp vụ, Use Case và bốn đặc tả chính.
- [ ] Hoàn thiện Sequence, Activity, sơ đồ lớp và lược đồ CSDL quan hệ.
- [ ] Thiết kế mockup và mô tả xử lý màn hình.
- [ ] Lập trình chức năng, tạo dữ liệu mẫu và kiểm thử tích hợp.
- [ ] Hoàn thiện báo cáo, slide và demo.

## Cấu trúc và tài liệu

| Đường dẫn | Nội dung |
| --- | --- |
| [`app/`](app/) | Khung ứng dụng Flask; giao diện và tài nguyên tĩnh sẽ được bổ sung. |
| [`database/init.sql`](database/init.sql) | Script tạo CSDL trống trên từng máy. |
| [`docs/`](docs/) | Phân tích yêu cầu và tài liệu làm việc nhóm. |
| [`The Diagrams/`](The%20Diagrams/) | Các file sơ đồ của nhóm. |
| [`.env.example`](.env.example) | Mẫu cấu hình kết nối MySQL. |

- [Phân tích yêu cầu](docs/phan-tich-yeu-cau.docx)
- [Hướng dẫn chạy Flask và MySQL chi tiết](docs/huong-dan-chay-flask-mysql-cho-thanh-vien.docx)
- [Theo dõi tiến độ buổi offline 03/11/2026](docs/theo-doi-offline-nha-khoa-03-11-2026.xlsx)

## Cài đặt và chạy

Hướng dẫn cho **Windows và PowerShell trong VS Code**. Cần cài Git, Python và MySQL Server; dùng MySQL Workbench để chạy SQL. Mỗi thành viên có CSDL riêng trên máy mình.

### 1. Lấy mã nguồn

Nếu chưa có dự án, chạy tại thư mục cha muốn lưu code:

```powershell
git clone https://github.com/BapDev06/dental-clinic-management-system.git
cd dental-clinic-management-system
git switch chore/flask-setup
```

Nếu đã clone, mở đúng thư mục dự án. Lưu hoặc commit thay đổi hiện có trước khi chạy:

```powershell
git fetch origin
git switch chore/flask-setup
git pull --ff-only origin chore/flask-setup
```

Branch `chore/flask-setup` dùng để kiểm tra khung Flask trước khi merge. Sau khi nhóm merge và thống nhất sử dụng `main`, thay tên branch trên bằng `main`. Không clone thêm bên trong một bản dự án đã có.

### 2. Tạo môi trường và cài thư viện

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Nếu PowerShell chặn kích hoạt, dùng trực tiếp Python của môi trường:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Khi đó, thay `python` trong các lệnh chạy bên dưới bằng `.\.venv\Scripts\python.exe`.

### 3. Tạo CSDL MySQL

Mở kết nối MySQL local trong **MySQL Workbench**, mở file `database/init.sql` và chạy bằng nút tia sét. Hoặc chạy đoạn SQL sau trong SQL Editor:

```sql
CREATE DATABASE IF NOT EXISTS dental_clinic_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

Hiện tại script chỉ tạo database trống, chưa tạo bảng nghiệp vụ hay dữ liệu mẫu. Git không đồng bộ dữ liệu MySQL giữa các máy.

### 4. Cấu hình môi trường

Tại thư mục gốc, tạo `.env` từ mẫu nếu chưa có:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Mở `.env`, điền thông tin MySQL của máy mình rồi lưu:

```dotenv
DB_HOST=localhost
DB_PORT=3306
DB_NAME=dental_clinic_db
DB_USER=root
DB_PASSWORD="MAT_KHAU_MYSQL_CUA_BAN"
```

Thay mật khẩu mẫu; sửa tài khoản hoặc port nếu máy dùng cấu hình khác. File `.env` nằm cùng cấp `requirements.txt` và không được commit.

### 5. Kiểm tra và khởi chạy

```powershell
python -m flask --app app check-db
```

Kết quả mong đợi: `Kết nối MySQL thành công: 1`.

```powershell
python -m flask --app app run --debug
```

Mở **http://127.0.0.1:5000** trên máy đang chạy. Trang chủ hiện thông báo ứng dụng đang chạy. Giữ terminal mở; nhấn **Ctrl+C** để dừng. Chế độ debug chỉ dùng khi phát triển cục bộ.

### 6. Chạy lại vào những lần sau

Mở đúng thư mục dự án, bảo đảm MySQL Server đang chạy, rồi:

```powershell
.\.venv\Scripts\Activate.ps1
python -m flask --app app check-db
python -m flask --app app run --debug
```

Không cần tạo lại môi trường hay database. Khi `requirements.txt` thay đổi, chạy lại lệnh cài thư viện. Xem tài liệu hướng dẫn chi tiết trong `docs/` nếu gặp lỗi.

## Làm việc nhóm

- Kiểm tra `git status`, lưu công việc và cập nhật nhánh trước khi bắt đầu.
- Dùng branch theo đầu việc; tạo Pull Request và kiểm tra trước khi merge vào `main`.
- Thống nhất thay đổi CSDL, phân quyền và quy định ảnh hưởng nhiều chức năng trước khi triển khai.
- Commit rõ nội dung, ví dụ `docs: update setup guide`, `feat: add appointment booking`.
- Không commit `.env`, mật khẩu, khóa API hoặc `.venv/`.

Dự án phục vụ học tập. Đề bài và hướng dẫn của giảng viên là căn cứ triển khai.
