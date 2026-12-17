# Hệ thống quản lý phòng khám nha khoa

**Dental Clinic Management System** · Đề tài 8 · Môn Công nghệ phần mềm

Website hỗ trợ đặt lịch khám, ghi nhận điều trị, kê thuốc, lập hóa đơn và báo cáo doanh thu. Dự án sử dụng **Python Flask và MySQL**.

## Thành viên nhóm

| Họ và tên | MSSV | Phụ trách chính |
| --- | --- | --- |
| Ngô Nhật Tuấn | 2451052277 | Điều phối, nền tảng Flask, tài khoản và phân quyền, danh mục dịch vụ, báo cáo doanh thu và tích hợp |
| Lương Thanh Tuấn | 2451052276 | Bệnh nhân, thông tin bác sĩ, đặt lịch, hóa đơn và thanh toán |
| Lê Nhân Nghĩa | 2451052165 | Phiếu điều trị, chỉ định dịch vụ, danh mục thuốc và kê thuốc |

Mỗi thành viên phụ trách phân tích, thiết kế, lập trình, kiểm thử và viết tài liệu.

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

Nhóm đang phân tích, thiết kế và chuẩn bị nền tảng ứng dụng.

- [x] Tạo repository và tài liệu làm việc chung.
- [x] Khởi tạo khung Flask, tạo CSDL trống và kiểm tra kết nối MySQL.
- [x] Xác nhận môi trường chạy được trên cả ba máy.
- [x] Chốt yêu cầu, quy định nghiệp vụ, Use Case và bốn đặc tả chính.
- [x] Hoàn thiện Sequence, Activity, sơ đồ lớp và lược đồ CSDL quan hệ.
- [x] Thiết kế mockup và mô tả xử lý màn hình.
- [ ] Lập trình chức năng, tạo dữ liệu mẫu và kiểm thử tích hợp.
- [ ] Hoàn thiện báo cáo, slide và demo.

## Cấu trúc và tài liệu

| Đường dẫn | Nội dung |
| --- | --- |
| [`app/`](app/) | Ứng dụng Flask, gồm cấu hình MySQL, route, giao diện và tài nguyên tĩnh. |
| [`database/schema_nha_khoa.sql`](database/schema_nha_khoa.sql) | Script tạo CSDL và các bảng nghiệp vụ. |
| [`database/seed_nha_khoa.sql`](database/seed_nha_khoa.sql) | Dữ liệu demo cho 17 bảng. Trình nhập Python tạo bản băm rồi chạy file này. |
| [`docs/`](docs/) | Mockup giao diện và tài liệu mô tả xử lý màn hình. |
| [`The Diagrams/`](The%20Diagrams/) | Các file sơ đồ của nhóm. |

### Thư mục phát triển

| Thư mục | Lưu gì và dùng để làm gì |
| --- | --- |
| [`app/models/`](app/models/) | Model SQLAlchemy ánh xạ bảng và quan hệ trong MySQL, chẳng hạn bệnh nhân, lịch khám, phiếu điều trị và hóa đơn. |
| [`app/index.py`](app/index.py) | Khai báo route bằng `@app.route(...)` trên ứng dụng Flask được tạo trong `app/__init__.py`. Các route nhận yêu cầu, kiểm tra quyền và gọi phần xử lý nghiệp vụ. |
| [`app/services/`](app/services/) | Logic nghiệp vụ và tích hợp dùng từ các route, chẳng hạn kiểm tra trùng lịch, giới hạn 5 lịch mỗi bác sĩ mỗi ngày, tính tiền hóa đơn và gửi xác nhận đặt lịch qua Email/SMS. |
| [`app/templates/`](app/templates/) | Mẫu HTML/Jinja mà Flask dùng để hiển thị website. Các màn hình danh sách khám, quản lý lịch và tra cứu lịch có thể đặt trong nhóm lịch khám, còn phiếu điều trị có nhóm riêng. |
| [`app/static/`](app/static/) | CSS, JavaScript và ảnh được phục vụ trực tiếp cho trình duyệt. |
| [`docs/mockups/`](docs/mockups/) | Bản thiết kế giao diện và mô tả xử lý từng màn hình để đưa vào báo cáo, gồm thao tác của người dùng, dữ liệu cần kiểm tra và cách hiển thị kết quả hoặc lỗi. |
| [`tests/`](tests/) | Mã kiểm thử chức năng và kiểm thử tích hợp, chẳng hạn đặt lịch trùng giờ, từ chối thuốc quá hạn và kiểm tra số tiền trên hóa đơn. |

Các thư mục trống có file `.gitkeep` để Git có thể theo dõi cấu trúc thư mục.

## Cài đặt và chạy

Hướng dẫn cho **Windows và PowerShell**. Cần cài Git, Python và MySQL Server. Có thể mở terminal trong VS Code hoặc PyCharm.

### 1. Lấy mã nguồn

Nếu chưa có dự án, chạy tại thư mục cha muốn lưu code:

```powershell
git clone --branch dev https://github.com/BapDev06/dental-clinic-management-system.git
cd dental-clinic-management-system
```

Nếu đã clone, mở đúng thư mục dự án. Lưu hoặc commit thay đổi hiện có trước khi chạy:

```powershell
git fetch origin
git switch dev
git pull --ff-only origin dev
```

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

### 3. Cấu hình `.env` trên từng máy

Trong thư mục gốc, tạo `.env` từ [`.env.example`](.env.example) nếu máy chưa có file này.

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
```

Mở `.env` trong VS Code hoặc PyCharm, điền mật khẩu MySQL của máy và khóa riêng cho Flask. Lưu file dưới dạng UTF-8. Chỉ chia sẻ `.env.example` với nhóm.

| Biến | Giá trị |
| --- | --- |
| `DB_PASSWORD` | Mật khẩu MySQL của `DB_USER`. Chỉ để trống nếu tài khoản MySQL thực sự dùng mật khẩu trống. |
| `SECRET_KEY` | Khóa ngẫu nhiên riêng cho phiên đăng nhập Flask |
| `DB_HOST` | `127.0.0.1` khi MySQL chạy trên máy này |
| `DB_PORT` | Mặc định `3306` |
| `DB_NAME` | Mặc định `dental_clinic_db` |
| `DB_USER` | Mặc định `root` |

Để tạo khóa một lần, chạy `python -c "import secrets; print(secrets.token_hex(32))"` rồi dán kết quả vào sau `SECRET_KEY=`. Nhập mật khẩu MySQL nguyên gốc, không cần mã hóa ký tự `@`. Nếu mật khẩu có khoảng trắng hoặc dấu `#`, đặt giá trị trong dấu nháy đơn.

Website và lệnh nhập dữ liệu cùng đọc file `.env` ở thư mục gốc. Mỗi biến có trong file sẽ được ưu tiên hơn giá trị trong Windows hoặc IDE, kể cả khi để trống. Biến không có trong file vẫn có thể lấy từ môi trường. Sau khi sửa `.env`, dừng và chạy lại ứng dụng. Không cần khai báo thêm biến trong Windows.

### 4. Tạo database và nhập dữ liệu demo

Bật MySQL Server. Tại thư mục gốc dự án, trong terminal đã kích hoạt `.venv`, chạy:

```powershell
python -m database.import_seed
```

Lệnh này tạo database được đặt trong `DB_NAME` và các bảng còn thiếu. Tài khoản MySQL cần có quyền tạo những mục chưa tồn tại. Khi terminal hiện tên database đích, hãy kiểm tra tên rồi nhập mật khẩu đăng nhập web dùng chung cho 19 tài khoản demo. Python băm mật khẩu và nhập dữ liệu cho 17 bảng trong một giao dịch.

Chỉ chạy lệnh trên khi thiết lập database trống. File `seed_nha_khoa.sql` cần biến `@seed_password_hash` do Python cung cấp trong cùng phiên MySQL, nên chạy riêng file này trong Workbench có thể khiến dữ liệu chỉ được nhập một phần.

Nếu database đã có dữ liệu, bỏ qua bước này. Để thử bộ dữ liệu mới riêng biệt, đổi `DB_NAME` trong `.env` thành tên một database thử nghiệm trống. Khi thử xong, đổi lại `DB_NAME` và khởi động lại Flask.

### 5. Khởi chạy

```powershell
python -m app.index
```

Mở **http://127.0.0.1:5000** trên máy đang chạy để xem trang đăng nhập. Giữ terminal mở và nhấn **Ctrl+C** để dừng. Chế độ debug chỉ dùng khi phát triển cục bộ.

Để kiểm tra luồng bác sĩ, chọn vai trò **Bác sĩ**, nhập `ngonhattuan` hoặc `bs.thanhtuan` và mật khẩu demo đã đặt ở bước 4.

### 6. Chạy lại vào những lần sau

Mở đúng thư mục dự án, bảo đảm MySQL Server đang chạy, rồi:

```powershell
.\.venv\Scripts\Activate.ps1
python -m app.index
```

Không cần tạo lại môi trường hay database. Khi `requirements.txt` thay đổi, chạy lại lệnh cài thư viện.

## Làm việc nhóm

- Kiểm tra `git status`, lưu công việc và cập nhật nhánh trước khi bắt đầu.
- Dùng branch theo đầu việc; tạo Pull Request và kiểm tra trước khi merge vào `main`.
- Thống nhất thay đổi CSDL, phân quyền và quy định ảnh hưởng nhiều chức năng trước khi triển khai.
- Commit rõ nội dung, ví dụ `docs: update setup guide`, `feat: add appointment booking`.
- Không commit `.env`, mật khẩu, khóa API hoặc `.venv/`.

Dự án phục vụ học tập.
