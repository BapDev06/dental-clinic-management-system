# Hệ thống quản lý phòng khám nha khoa

**Dental Clinic Management System** · Đề tài 8 · Môn Công nghệ phần mềm

Website hỗ trợ đặt lịch khám, ghi nhận điều trị, kê thuốc, lập hóa đơn và báo cáo doanh thu. Dự án sử dụng **Python Flask và MySQL**.

## Thành viên nhóm

| Họ và tên | MSSV | Phụ trách chính |
| --- | --- | --- |
| Ngô Nhật Tuấn | 2451052277 | Bác sĩ: danh sách khám, phiếu điều trị, kê thuốc. Nền tảng Flask và tích hợp |
| Lương Thanh Tuấn | 2451052276 | Bệnh nhân: đặt lịch trực tuyến, tra cứu và hủy lịch, trang thanh toán |
| Lê Nhân Nghĩa | 2451052165 | Thu ngân: quản lý lịch, đặt lịch tại quầy, hóa đơn. Quản lý: báo cáo doanh thu |

Bảng trên chia theo chức năng lập trình. Mockup, sơ đồ, đặc tả và kiểm thử do cả nhóm cùng thực hiện.

- **Giảng viên hướng dẫn:** ThS. Nguyễn Trung Hậu.
- **Lớp / học kỳ:** DH24IT01 / Học kỳ 1 2026–2027.

## Công nghệ

- **Backend:** Python, Flask, Flask-Login, Flask-SQLAlchemy.
- **Cơ sở dữ liệu:** MySQL 8, kết nối qua PyMySQL.
- **Frontend:** HTML/Jinja, CSS, JavaScript, Bootstrap 5 và Chart.js. Hai thư viện giao diện tải từ CDN nên trình duyệt cần có Internet.
- **Quản lý mã nguồn:** Git, GitHub.

Các phiên bản thư viện được ghi trong [`requirements.txt`](requirements.txt).

## Chức năng

Năm chức năng chính có đặc tả chi tiết trong [`Đặc tả 5 chức năng chính.docx`](The%20Diagrams/Đặc%20tả%205%20chức%20năng%20chính.docx):

| Mã | Chức năng | Nội dung |
| --- | --- | --- |
| UC01 | Đặt lịch khám | Bệnh nhân đặt trực tuyến, chọn ngày giờ và một hoặc nhiều dịch vụ. Nếu không chọn bác sĩ, hệ thống tìm bác sĩ còn lịch trống. |
| UC02 | Lập hóa đơn | Thu ngân lập hóa đơn gồm tiền dịch vụ, tiền thuốc và VAT 10%, sau đó xác nhận thanh toán tiền mặt hoặc chuyển khoản. |
| UC03 | Lập phiếu điều trị | Bác sĩ ghi chẩn đoán, hướng điều trị, ghi chú và các dịch vụ thực hiện. |
| UC04 | Kê thuốc | Bác sĩ ghi thuốc, liều dùng, số ngày và số lượng. Hệ thống kiểm tra hạn sử dụng và danh mục được phép kê. |
| UC05 | Báo cáo doanh thu | Quản lý xem doanh thu đã thu theo từng ngày trong tháng, lọc theo bác sĩ, kèm biểu đồ. |

Ngoài ra, hệ thống có đăng ký và đăng nhập theo vai trò, bệnh nhân tra cứu và hủy lịch, thu ngân duyệt lịch, tiếp nhận bệnh nhân và đặt lịch tại quầy.

### Luồng xử lý một lần khám

1. Bệnh nhân đặt lịch trực tuyến, lịch ở trạng thái **Chờ xác nhận**. Lịch đặt tại quầy được xác nhận ngay.
2. Thu ngân duyệt lịch, sau đó tiếp nhận bệnh nhân vào đúng ngày hẹn.
3. Bác sĩ gọi khám, lưu phiếu điều trị và kê thuốc nếu cần.
4. Thu ngân lập hóa đơn rồi xác nhận thanh toán.
5. Quản lý xem các hóa đơn đã thanh toán trong báo cáo doanh thu.

### Quy định chính

- Mỗi bác sĩ nhận tối đa 5 lịch mỗi ngày và không có hai lịch trùng giờ.
- Bệnh nhân chỉ hủy được lịch của mình khi lịch còn chờ xác nhận.
- Mỗi lịch khám có tối đa một phiếu điều trị; mỗi phiếu điều trị có tối đa một phiếu kê thuốc và một hóa đơn.
- Không thể kê thuốc sau khi thu ngân đã lập hóa đơn.
- Mã QR ở trang thanh toán chỉ để minh họa. Hệ thống không kết nối cổng thanh toán; thu ngân là người xác nhận đã thu tiền.

## Tiến độ

- [x] Phân tích yêu cầu, Use Case và đặc tả năm chức năng chính.
- [x] Thiết kế sơ đồ, cơ sở dữ liệu và mockup giao diện.
- [x] Lập trình chức năng cho bốn vai trò và tạo dữ liệu mẫu.
- [x] Tích hợp các phần của nhóm.
- [ ] Hoàn thiện báo cáo, slide và demo.

## Cấu trúc và tài liệu

| Đường dẫn | Nội dung |
| --- | --- |
| [`app/index.py`](app/index.py) | Route đăng nhập, đăng ký, bác sĩ, thu ngân và quản lý. |
| [`app/partient.py`](app/partient.py) | Route của bệnh nhân. |
| [`app/dao.py`](app/dao.py) | Truy vấn và cập nhật dữ liệu. |
| [`app/models/`](app/models/) | Model SQLAlchemy ánh xạ các bảng MySQL. |
| [`app/services/`](app/services/) | Xử lý đặt lịch, phiếu điều trị và kê thuốc. |
| [`app/templates/`](app/templates/), [`app/static/`](app/static/) | Giao diện HTML/Jinja, CSS, JavaScript và hình ảnh. |
| [`database/`](database/) | Script tạo 16 bảng, dữ liệu mẫu, trình nhập dữ liệu và [sơ đồ EER](database/EER%20Diagram.png). |
| [`docs/mockups/`](docs/mockups/) | Mockup giao diện theo từng vai trò. |
| [`The Diagrams/`](The%20Diagrams/) | Đặc tả và file Astah của các sơ đồ Use Case, Class, Component, Sequence, Activity. |
| [`The Diagrams/image_diagram/`](The%20Diagrams/image_diagram/) | Ảnh xuất từ các sơ đồ trên. |
| [`tests/`](tests/) | Kiểm thử tự động. |

## Cài đặt và chạy

Hướng dẫn cho **Windows và PowerShell**. Cần cài Git, Python và MySQL Server. Có thể mở terminal trong VS Code hoặc PyCharm.

### 1. Lấy mã nguồn

Nếu chưa có dự án, chạy tại thư mục cha muốn lưu code:

```powershell
git clone https://github.com/BapDev06/dental-clinic-management-system.git
cd dental-clinic-management-system
```

Nếu đã clone, mở đúng thư mục dự án. Lưu hoặc commit thay đổi hiện có trước khi chạy:

```powershell
git fetch origin
git switch main
git pull --ff-only origin main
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

Lệnh này tạo database được đặt trong `DB_NAME` và các bảng còn thiếu. Tài khoản MySQL cần có quyền tạo những mục chưa tồn tại. Khi terminal hiện tên database đích, hãy kiểm tra tên rồi nhập mật khẩu đăng nhập web dùng chung cho 19 tài khoản demo. Python băm mật khẩu và nhập dữ liệu cho 16 bảng trong một giao dịch.

Chỉ chạy lệnh trên khi thiết lập database trống. File `seed_nha_khoa.sql` cần biến `@seed_password_hash` do Python cung cấp trong cùng phiên MySQL, nên chạy riêng file này trong Workbench có thể khiến dữ liệu chỉ được nhập một phần.

Nếu database đã có dữ liệu, bỏ qua bước này. Để thử bộ dữ liệu mới riêng biệt, đổi `DB_NAME` trong `.env` thành tên một database thử nghiệm trống. Khi thử xong, đổi lại `DB_NAME` và khởi động lại Flask.

### 5. Khởi chạy

```powershell
python -m app.index
```

Mở **http://127.0.0.1:5000** trên máy đang chạy để xem trang đăng nhập. Giữ terminal mở và nhấn **Ctrl+C** để dừng. Chế độ debug chỉ dùng khi phát triển cục bộ.

Đăng nhập bằng một tài khoản demo dưới đây, chọn đúng vai trò và dùng mật khẩu đã đặt ở bước 4:

| Vai trò | Tài khoản demo |
| --- | --- |
| Bệnh nhân | `leha`, `luongthanhtuan` |
| Bác sĩ | `ngonhattuan`, `bs.thanhtuan` |
| Thu ngân | `lenhannghia`, `tn02` |
| Quản lý | `luongnhatnghia` |

### 6. Chạy lại vào những lần sau

Mở đúng thư mục dự án, bảo đảm MySQL Server đang chạy, rồi:

```powershell
.\.venv\Scripts\Activate.ps1
python -m app.index
```

Không cần tạo lại môi trường hay database. Khi `requirements.txt` thay đổi, chạy lại lệnh cài thư viện.

## Kiểm thử

Sau khi cài thư viện và tạo `.env`, chạy tại thư mục gốc:

```powershell
python -m unittest discover -s tests -v
```

Các bài kiểm thử dùng SQLite trong bộ nhớ nên không thay đổi dữ liệu MySQL. Nội dung gồm phân quyền, điều kiện gọi khám, lưu thông tin bệnh nhân khi đặt lịch và dữ liệu kê thuốc.

## Làm việc nhóm

- Kiểm tra `git status`, lưu công việc và cập nhật nhánh trước khi bắt đầu.
- Dùng branch theo đầu việc; tạo Pull Request và kiểm tra trước khi merge vào `main`.
- Thống nhất thay đổi CSDL, phân quyền và quy định ảnh hưởng nhiều chức năng trước khi triển khai.
- Commit rõ nội dung, ví dụ `docs: update setup guide`, `feat: add appointment booking`.
- Không commit `.env`, mật khẩu, khóa API hoặc `.venv/`.

Dự án phục vụ học tập.
