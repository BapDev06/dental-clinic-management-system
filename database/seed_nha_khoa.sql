SET NAMES utf8mb4;

-- Chạy python -m database.import_seed để nhập vào database được chọn bằng DB_NAME.

INSERT INTO benh_nhan (maBN, hoTen, gioiTinh, diaChi, SDT, email, ngaySinh) VALUES
    ('BN01', 'Lê Hà', 'Nữ', 'Quận 1, TP.HCM', '0901234567', 'leha@example.com', '2006-07-31'),
    ('BN02', 'Nguyễn An', 'Nam', 'TP.HCM', NULL, NULL, '1998-03-12'),
    ('BN03', 'Trần Minh', 'Nam', 'TP.HCM', NULL, NULL, '2000-08-10'),
    ('BN04', 'Lương Thanh Tuấn', 'Nam', 'Nữ Dân Công, Bình Chánh, TP.HCM', '0966872445', '2451052276tuan@ou.edu.vn', '2006-03-12'),
    ('BN05', 'Phạm Ngọc Mai', 'Nữ', 'Bình Thạnh, TP.HCM', '0900000005', 'bn05@example.com', '1999-05-12'),
    ('BN06', 'Võ Minh Khang', 'Nam', 'Mỹ Tho', '0900000006', 'bn06@example.com', '2002-04-07'),
    ('BN07', 'Trần Thu Trang', 'Nữ', 'Gò Vấp, TP.HCM', '0900000007', 'bn07@example.com', '1995-08-20'),
    ('BN08', 'Đặng Quốc Bảo', 'Nam', 'Thủ Đức, TP.HCM', '0900000008', 'bn08@example.com', '1989-11-16'),
    ('BN09', 'Nguyễn Hoài An', 'Nữ', 'Bình Chánh, TP.HCM', '0900000009', 'bn09@example.com', '2001-06-25'),
    ('BN10', 'Đỗ Gia Huy', 'Nam', 'Tân Bình, TP.HCM', '0900000010', 'bn10@example.com', '2004-01-08');

INSERT INTO nhan_vien (maNV, hoTen, gioiTinh, ngayVaoLam) VALUES
    ('BS01', 'Ngô Nhật Tuấn', 'Nam', '2023-01-05'),
    ('BS02', 'Lương Thanh Tuấn', 'Nam', '2023-01-05'),
    ('BS03', 'Trần Bảo Ngọc', 'Nữ', '2024-03-01'),
    ('BS04', 'Phạm Minh Hoàng', 'Nam', '2024-03-01'),
    ('BS05', 'Võ Thanh Trúc', 'Nữ', '2024-03-01'),
    ('TN01', 'Lê Nhân Nghĩa', 'Nam', '2023-01-05'),
    ('TN02', 'Nguyễn Thảo Vy', 'Nữ', '2024-03-01'),
    ('TN03', 'Đỗ Hoàng Nam', 'Nam', '2024-03-01'),
    ('QL01', 'Lương Nhật Nghĩa', 'Nam', '2023-01-05');

INSERT INTO bac_si (maNV, bangCap, kinhNghiem) VALUES
    ('BS01', 'Bác sĩ Răng Hàm Mặt', 6),
    ('BS02', 'Bác sĩ Răng Hàm Mặt', 4),
    ('BS03', 'Bác sĩ Răng Hàm Mặt', 5),
    ('BS04', 'Bác sĩ Răng Hàm Mặt', 8),
    ('BS05', 'Bác sĩ Răng Hàm Mặt', 4);

INSERT INTO thu_ngan (maNV, caLamViec) VALUES
    ('TN01', 'Ca ngày'),
    ('TN02', 'Ca sáng'),
    ('TN03', 'Ca chiều');

INSERT INTO quan_ly (maNV, ngayBoNhiem) VALUES
    ('QL01', '2024-01-10');

-- Trình nhập Python truyền bản băm của mật khẩu demo vào phiên MySQL này.
INSERT INTO tai_khoan (maTK, tenTK, matKhau, vaiTro, maBN, maNV) VALUES
    ('TK01', 'leha', @seed_password_hash, 'benh-nhan', 'BN01', NULL),
    ('TK02', 'luongthanhtuan', @seed_password_hash, 'benh-nhan', 'BN04', NULL),
    ('TK03', 'ngonhattuan', @seed_password_hash, 'bac-si', NULL, 'BS01'),
    ('TK04', 'bs.thanhtuan', @seed_password_hash, 'bac-si', NULL, 'BS02'),
    ('TK05', 'lenhannghia', @seed_password_hash, 'thu-ngan', NULL, 'TN01'),
    ('TK06', 'luongnhatnghia', @seed_password_hash, 'quan-ly', NULL, 'QL01'),
    ('TK07', 'bn02', @seed_password_hash, 'benh-nhan', 'BN02', NULL),
    ('TK08', 'bn03', @seed_password_hash, 'benh-nhan', 'BN03', NULL),
    ('TK09', 'bn05', @seed_password_hash, 'benh-nhan', 'BN05', NULL),
    ('TK10', 'bn06', @seed_password_hash, 'benh-nhan', 'BN06', NULL),
    ('TK11', 'bn07', @seed_password_hash, 'benh-nhan', 'BN07', NULL),
    ('TK12', 'bn08', @seed_password_hash, 'benh-nhan', 'BN08', NULL),
    ('TK13', 'bn09', @seed_password_hash, 'benh-nhan', 'BN09', NULL),
    ('TK14', 'bn10', @seed_password_hash, 'benh-nhan', 'BN10', NULL),
    ('TK15', 'bs03', @seed_password_hash, 'bac-si', NULL, 'BS03'),
    ('TK16', 'bs04', @seed_password_hash, 'bac-si', NULL, 'BS04'),
    ('TK17', 'bs05', @seed_password_hash, 'bac-si', NULL, 'BS05'),
    ('TK18', 'tn02', @seed_password_hash, 'thu-ngan', NULL, 'TN02'),
    ('TK19', 'tn03', @seed_password_hash, 'thu-ngan', NULL, 'TN03');

INSERT INTO dich_vu (maDV, tenDichVu, chiPhi) VALUES
    ('DV01', 'Khám & Tư vấn tổng quát', 100000),
    ('DV02', 'Cạo vôi răng & Đánh bóng', 300000),
    ('DV03', 'Niềng răng / Chỉnh nha', 25000000),
    ('DV04', 'Nhổ răng', 500000),
    ('DV05', 'Tẩy trắng răng', 2000000),
    ('DV06', 'Trám răng', 300000);

INSERT INTO thuoc (maThuoc, tenThuoc, donViTinh, donGia, hanSuDung, duocPhepKe) VALUES
    ('MT01', 'Paracetamol', 'Viên', 1000, '2027-12-31', 1),
    ('MT02', 'Ibuprofen', 'Viên', 2000, '2027-09-30', 1),
    ('MT03', 'Chlorhexidine gluconate dạng súc miệng', 'Chai', 60000, '2028-06-30', 1),
    ('MT04', 'Natri clorid 0,9%', 'Chai', 9000, '2028-12-31', 1),
    ('MT05', 'Gel fluor trung tính', 'Tuýp', 45000, '2028-12-31', 1),
    ('MT06', 'Benzydamine dạng súc miệng', 'Chai', 75000, '2028-12-31', 1),
    ('MT07', 'Povidone iodine dạng súc miệng', 'Chai', 48000, '2028-12-31', 1),
    ('MT08', 'Amoxicillin', 'Viên', 2500, '2028-12-31', 1),
    ('MT09', 'Metronidazole', 'Viên', 1800, '2028-12-31', 1),
    ('MT10', 'Clindamycin', 'Viên', 4500, '2028-12-31', 1),
    ('MT11', 'Naproxen', 'Viên', 3500, '2028-12-31', 1),
    ('MT12', 'Lidocaine dạng gel', 'Tuýp', 38000, '2028-12-31', 1),
    ('MT13', 'Nystatin dạng hỗn dịch', 'Chai', 56000, '2028-12-31', 1),
    ('MT14', 'Cetylpyridinium chloride dạng súc miệng', 'Chai', 52000, '2026-09-30', 1),
    ('MT15', 'Natri fluorid dạng súc miệng', 'Chai', 65000, '2028-12-31', 0);

INSERT INTO lich_kham (maLK, ngayKham, gioKham, trangThai, maBN, maThuNgan) VALUES
    ('LK101', '2026-11-25', '08:00:00', 'CHO_XAC_NHAN', 'BN02', NULL),
    ('LK102', '2026-11-25', '09:00:00', 'DA_XAC_NHAN', 'BN02', 'TN01'),
    ('LK103', '2026-11-25', '10:00:00', 'CHO_KHAM', 'BN03', 'TN01'),
    ('LK104', '2026-11-25', '13:00:00', 'DA_KHAM', 'BN01', 'TN01'),
    ('LK105', '2026-11-18', '14:00:00', 'DA_KHAM', 'BN02', 'TN01'),
    ('LK106', '2026-11-25', '15:00:00', 'CHO_XAC_NHAN', 'BN01', NULL),
    ('LK107', '2024-02-10', '07:00:00', 'DA_HUY', 'BN01', NULL),
    ('LK108', '2025-11-18', '14:00:00', 'DA_KHAM', 'BN01', 'TN01'),
    ('LK109', '2026-10-10', '08:00:00', 'DA_KHAM', 'BN01', 'TN01'),
    ('LK01', '2026-11-20', '09:00:00', 'DA_KHAM', 'BN04', 'TN01'),
    ('LK110', '2026-11-25', '11:00:00', 'DA_KHAM', 'BN04', 'TN01'),
    ('LK111', '2026-12-09', '08:00:00', 'CHO_KHAM', 'BN05', 'TN02'),
    ('LK112', '2026-12-09', '09:00:00', 'DA_XAC_NHAN', 'BN06', 'TN02'),
    ('LK113', '2026-12-09', '10:00:00', 'CHO_KHAM', 'BN07', 'TN02'),
    ('LK114', '2026-12-09', '11:00:00', 'CHO_XAC_NHAN', 'BN08', NULL),
    ('LK115', '2026-12-09', '12:00:00', 'DA_XAC_NHAN', 'BN09', 'TN03'),
    ('LK116', '2026-12-09', '13:00:00', 'CHO_XAC_NHAN', 'BN10', NULL),
    ('LK117', '2026-11-01', '08:00:00', 'DA_KHAM', 'BN01', 'TN01'),
    ('LK118', '2026-11-02', '09:00:00', 'DA_KHAM', 'BN04', 'TN02'),
    ('LK119', '2026-11-03', '10:00:00', 'DA_KHAM', 'BN05', 'TN03'),
    ('LK120', '2026-11-04', '13:00:00', 'DA_KHAM', 'BN06', 'TN01'),
    ('LK121', '2026-11-06', '14:00:00', 'DA_KHAM', 'BN07', 'TN02'),
    ('LK122', '2026-11-07', '15:00:00', 'DA_KHAM', 'BN08', 'TN03'),
    ('LK123', '2026-11-08', '08:00:00', 'DA_KHAM', 'BN09', 'TN01'),
    ('LK124', '2026-11-10', '09:00:00', 'DA_KHAM', 'BN10', 'TN02'),
    ('LK125', '2026-11-11', '10:00:00', 'DA_KHAM', 'BN01', 'TN03'),
    ('LK126', '2026-11-13', '13:00:00', 'DA_KHAM', 'BN04', 'TN01'),
    ('LK127', '2026-11-14', '14:00:00', 'DA_KHAM', 'BN05', 'TN02'),
    ('LK128', '2026-11-16', '15:00:00', 'DA_KHAM', 'BN06', 'TN03'),
    ('LK129', '2026-11-17', '08:00:00', 'DA_KHAM', 'BN07', 'TN01'),
    ('LK130', '2026-11-19', '09:00:00', 'DA_KHAM', 'BN08', 'TN02');

INSERT INTO lich_kham_dich_vu (maLK, maDV) VALUES
    ('LK101', 'DV02'),
    ('LK102', 'DV02'),
    ('LK103', 'DV01'),
    ('LK104', 'DV01'),
    ('LK105', 'DV05'),
    ('LK106', 'DV03'),
    ('LK107', 'DV04'),
    ('LK108', 'DV05'),
    ('LK109', 'DV02'),
    ('LK01', 'DV02'),
    ('LK110', 'DV01'),
    ('LK111', 'DV01'),
    ('LK112', 'DV02'),
    ('LK113', 'DV06'),
    ('LK114', 'DV04'),
    ('LK115', 'DV05'),
    ('LK116', 'DV03'),
    ('LK117', 'DV02'),
    ('LK118', 'DV01'),
    ('LK119', 'DV01'),
    ('LK120', 'DV01'),
    ('LK121', 'DV05'),
    ('LK122', 'DV01'),
    ('LK123', 'DV02'),
    ('LK124', 'DV01'),
    ('LK125', 'DV01'),
    ('LK126', 'DV01'),
    ('LK127', 'DV05'),
    ('LK128', 'DV01'),
    ('LK129', 'DV02'),
    ('LK130', 'DV01'),
	('LK130', 'DV06');

INSERT INTO lich_kham_bac_si (maLK, maBS) VALUES
    ('LK101', 'BS01'),
    ('LK102', 'BS01'),
    ('LK103', 'BS01'),
    ('LK104', 'BS01'),
    ('LK105', 'BS01'),
    ('LK106', 'BS01'),
    ('LK107', 'BS02'),
    ('LK108', 'BS02'),
    ('LK109', 'BS01'),
    ('LK01', 'BS02'),
    ('LK110', 'BS02'),
    ('LK111', 'BS03'),
    ('LK112', 'BS04'),
    ('LK113', 'BS05'),
    ('LK114', 'BS03'),
    ('LK115', 'BS04'),
    ('LK116', 'BS05'),
    ('LK117', 'BS01'),
    ('LK118', 'BS02'),
    ('LK119', 'BS03'),
    ('LK120', 'BS04'),
    ('LK121', 'BS05'),
    ('LK122', 'BS01'),
    ('LK123', 'BS02'),
    ('LK124', 'BS03'),
    ('LK125', 'BS04'),
    ('LK126', 'BS05'),
    ('LK127', 'BS01'),
    ('LK128', 'BS02'),
    ('LK129', 'BS03'),
    ('LK130', 'BS04');

INSERT INTO thong_bao_xac_nhan (maTB, noiDung, kenhGui, ngayGui, maLK) VALUES
    ('TB01', 'Lịch khám đã được xác nhận.', 'Email', '2026-11-24', 'LK102'),
    ('TB02', 'Nha Khoa TNT xác nhận lịch LK117 lúc 08:00 ngày 01/11/2026.', 'SMS', '2026-10-31', 'LK117'),
    ('TB03', 'Nha Khoa TNT xác nhận lịch LK118 lúc 09:00 ngày 02/11/2026.', 'Email', '2026-11-01', 'LK118'),
    ('TB04', 'Nha Khoa TNT xác nhận lịch LK119 lúc 10:00 ngày 03/11/2026.', 'SMS', '2026-11-02', 'LK119'),
    ('TB05', 'Nha Khoa TNT xác nhận lịch LK120 lúc 13:00 ngày 04/11/2026.', 'Email', '2026-11-03', 'LK120'),
    ('TB06', 'Nha Khoa TNT xác nhận lịch LK121 lúc 14:00 ngày 06/11/2026.', 'SMS', '2026-11-05', 'LK121'),
    ('TB07', 'Nha Khoa TNT xác nhận lịch LK122 lúc 15:00 ngày 07/11/2026.', 'Email', '2026-11-06', 'LK122'),
    ('TB08', 'Nha Khoa TNT xác nhận lịch LK123 lúc 08:00 ngày 08/11/2026.', 'SMS', '2026-11-07', 'LK123'),
    ('TB09', 'Nha Khoa TNT xác nhận lịch LK124 lúc 09:00 ngày 10/11/2026.', 'Email', '2026-11-09', 'LK124'),
    ('TB10', 'Nha Khoa TNT xác nhận lịch LK125 lúc 10:00 ngày 11/11/2026.', 'SMS', '2026-11-10', 'LK125'),
    ('TB11', 'Nha Khoa TNT xác nhận lịch LK126 lúc 13:00 ngày 13/11/2026.', 'Email', '2026-11-12', 'LK126'),
    ('TB12', 'Nha Khoa TNT xác nhận lịch LK127 lúc 14:00 ngày 14/11/2026.', 'SMS', '2026-11-13', 'LK127'),
    ('TB13', 'Nha Khoa TNT xác nhận lịch LK128 lúc 15:00 ngày 16/11/2026.', 'Email', '2026-11-15', 'LK128'),
    ('TB14', 'Nha Khoa TNT xác nhận lịch LK129 lúc 08:00 ngày 17/11/2026.', 'SMS', '2026-11-16', 'LK129'),
    ('TB15', 'Nha Khoa TNT xác nhận lịch LK130 lúc 09:00 ngày 19/11/2026.', 'Email', '2026-11-18', 'LK130');

INSERT INTO phieu_dieu_tri (maPhieuDT, chanDoan, huongDieuTri, ghiChu, maLK, maBS) VALUES
    ('DT01', 'Sâu răng', 'Khám tổng quát và trám răng', 'Uống thuốc theo chỉ định', 'LK104', 'BS01'),
    ('DT02', 'Có cao răng', 'Cạo vôi răng & Đánh bóng', NULL, 'LK109', 'BS01'),
    ('DT03', 'Răng nhiễm màu', 'Tẩy trắng răng', NULL, 'LK105', 'BS01'),
    ('DT04', 'Có cao răng', 'Cạo vôi răng & Đánh bóng', NULL, 'LK01', 'BS02'),
    ('DT05', 'Răng nhiễm màu', 'Tẩy trắng răng', NULL, 'LK108', 'BS02'),
    ('DT06', 'Khám răng định kỳ, chưa ghi nhận bất thường.', 'Chưa chỉ định điều trị bổ sung trong lần khám này.', NULL, 'LK110', 'BS02'),
    ('DT07', 'Cao răng', 'Cạo vôi và đánh bóng', NULL, 'LK117', 'BS01'),
    ('DT08', 'Sâu răng', 'Khám và trám răng', NULL, 'LK118', 'BS02'),
    ('DT09', 'Khám định kỳ', 'Khám và tư vấn', NULL, 'LK119', 'BS03'),
    ('DT10', 'Tái khám sau nhổ răng', 'Kiểm tra tại chỗ', NULL, 'LK120', 'BS04'),
    ('DT11', 'Răng nhiễm màu', 'Tẩy trắng răng', NULL, 'LK121', 'BS05'),
    ('DT12', 'Răng có chỉ định nhổ', 'Khám và nhổ răng', NULL, 'LK122', 'BS01'),
    ('DT13', 'Cao răng', 'Cạo vôi và đánh bóng', NULL, 'LK123', 'BS02'),
    ('DT14', 'Sâu răng', 'Khám và trám răng', NULL, 'LK124', 'BS03'),
    ('DT15', 'Khám định kỳ', 'Khám và tư vấn', NULL, 'LK125', 'BS04'),
    ('DT16', 'Tái khám sau nhổ răng', 'Kiểm tra tại chỗ', NULL, 'LK126', 'BS05'),
    ('DT17', 'Răng nhiễm màu', 'Tẩy trắng răng', NULL, 'LK127', 'BS01'),
    ('DT18', 'Răng có chỉ định nhổ', 'Khám và nhổ răng', NULL, 'LK128', 'BS02'),
    ('DT19', 'Cao răng', 'Cạo vôi và đánh bóng', NULL, 'LK129', 'BS03'),
    ('DT20', 'Sâu răng', 'Khám và trám răng', NULL, 'LK130', 'BS04');

INSERT INTO chi_tiet_dieu_tri (maPhieuDT, maDV, soLuong, donGiaApDung) VALUES
    ('DT01', 'DV01', 1, 100000),
    ('DT01', 'DV06', 1, 300000),
    ('DT02', 'DV02', 1, 300000),
    ('DT03', 'DV05', 1, 2000000),
    ('DT04', 'DV02', 1, 300000),
    ('DT05', 'DV05', 1, 2000000),
    ('DT06', 'DV01', 1, 100000),
    ('DT07', 'DV02', 1, 300000),
    ('DT08', 'DV01', 1, 100000),
    ('DT08', 'DV06', 2, 300000),
    ('DT09', 'DV01', 1, 100000),
    ('DT10', 'DV01', 1, 100000),
    ('DT11', 'DV05', 1, 2000000),
    ('DT12', 'DV01', 1, 100000),
    ('DT12', 'DV04', 1, 500000),
    ('DT13', 'DV02', 1, 300000),
    ('DT14', 'DV01', 1, 100000),
    ('DT14', 'DV06', 2, 300000),
    ('DT15', 'DV01', 1, 100000),
    ('DT16', 'DV01', 1, 100000),
    ('DT17', 'DV05', 1, 2000000),
    ('DT18', 'DV01', 1, 100000),
    ('DT18', 'DV04', 1, 500000),
    ('DT19', 'DV02', 1, 300000),
    ('DT20', 'DV01', 1, 100000),
	('DT20', 'DV06', 2, 300000);

INSERT INTO phieu_ke_thuoc (maPhieuKT, ngayKe, loiDan, maPhieuDT, maBS) VALUES
    ('KT01', '2026-11-25', 'Uống sau khi ăn', 'DT01', 'BS01'),
    ('KT02', '2026-11-20', 'Dữ liệu minh họa', 'DT04', 'BS02'),
    ('KT03', '2026-11-01', 'Phiếu mẫu phục vụ kiểm thử.', 'DT07', 'BS01'),
    ('KT04', '2026-11-02', 'Phiếu mẫu phục vụ kiểm thử.', 'DT08', 'BS02'),
    ('KT05', '2026-11-04', 'Phiếu mẫu phục vụ kiểm thử.', 'DT10', 'BS04'),
    ('KT06', '2026-11-07', 'Phiếu mẫu phục vụ kiểm thử.', 'DT12', 'BS01'),
    ('KT07', '2026-11-08', 'Phiếu mẫu phục vụ kiểm thử.', 'DT13', 'BS02'),
    ('KT08', '2026-11-10', 'Phiếu mẫu phục vụ kiểm thử.', 'DT14', 'BS03'),
    ('KT09', '2026-11-13', 'Phiếu mẫu phục vụ kiểm thử.', 'DT16', 'BS05'),
    ('KT10', '2026-11-16', 'Phiếu mẫu phục vụ kiểm thử.', 'DT18', 'BS02'),
    ('KT11', '2026-11-17', 'Phiếu mẫu phục vụ kiểm thử.', 'DT19', 'BS03'),
    ('KT12', '2026-11-19', 'Phiếu mẫu phục vụ kiểm thử.', 'DT20', 'BS04');

INSERT INTO chi_tiet_ke_thuoc (maPhieuKT, maThuoc, lieuDung, donViLieuDung, soNgay, soLuongCap, donGiaApDung) VALUES
    ('KT01', 'MT01', 2, 'lần/ngày', 15, 30, 1000),
    ('KT02', 'MT01', 2, 'lần/ngày', 5, 10, 1000),
    ('KT02', 'MT02', 2, 'lần/ngày', 10, 20, 2000),
    ('KT03', 'MT03', 1, 'lần/ngày', 3, 1, 60000),
    ('KT04', 'MT04', 1, 'lần/ngày', 3, 1, 9000),
    ('KT05', 'MT04', 1, 'lần/ngày', 3, 1, 9000),
    ('KT06', 'MT01', 1, 'viên/lần', 4, 4, 1000),
    ('KT06', 'MT04', 1, 'lần/ngày', 3, 1, 9000),
    ('KT07', 'MT03', 1, 'lần/ngày', 3, 1, 60000),
    ('KT08', 'MT04', 1, 'lần/ngày', 3, 1, 9000),
    ('KT09', 'MT04', 1, 'lần/ngày', 3, 1, 9000),
    ('KT10', 'MT01', 1, 'viên/lần', 4, 4, 1000),
    ('KT10', 'MT04', 1, 'lần/ngày', 3, 1, 9000),
    ('KT11', 'MT03', 1, 'lần/ngày', 3, 1, 60000),
    ('KT12', 'MT04', 1, 'lần/ngày', 3, 1, 9000);

INSERT INTO phieu_hoa_don_thanh_toan (maPhieuHDTT, ngayLap, tienDichVu, tienThuoc, thueVAT, phuongThucThanhToan, trangThaiThanhToan, thoiDiemThanhToan, maPhieuDT, maThuNgan) VALUES
    ('HD01', '2026-11-25', 400000, 30000, 43000, 'TienMat', 'ChuaThanhToan', NULL, 'DT01', 'TN01'),
    ('HD02', '2026-11-20', 300000, 50000, 35000, 'ChuyenKhoan', 'ChuaThanhToan', NULL, 'DT04', 'TN01'),
    ('HD03', '2026-11-18', 2000000, 0, 200000, 'TienMat', 'DaThanhToan', '2026-11-18 15:00:00', 'DT03', 'TN01'),
    ('HD04', '2026-10-10', 300000, 0, 30000, 'TienMat', 'DaThanhToan', '2026-10-10 10:00:00', 'DT02', 'TN01'),
    ('HD05', '2025-11-18', 2000000, 0, 200000, 'ChuyenKhoan', 'DaThanhToan', '2025-11-18 16:00:00', 'DT05', 'TN01'),
    ('HD06', '2026-11-01', 300000, 60000, 36000, 'TienMat', 'DaThanhToan', '2026-11-01 08:50:00', 'DT07', 'TN01'),
    ('HD07', '2026-11-02', 700000, 9000, 70900, 'ChuyenKhoan', 'DaThanhToan', '2026-11-02 09:50:00', 'DT08', 'TN02'),
    ('HD08', '2026-11-03', 100000, 0, 10000, 'TienMat', 'DaThanhToan', '2026-11-03 10:50:00', 'DT09', 'TN03'),
    ('HD09', '2026-11-04', 100000, 9000, 10900, 'ChuyenKhoan', 'DaThanhToan', '2026-11-04 13:50:00', 'DT10', 'TN01'),
    ('HD10', '2026-11-06', 2000000, 0, 200000, 'TienMat', 'DaThanhToan', '2026-11-06 14:50:00', 'DT11', 'TN02'),
    ('HD11', '2026-11-07', 600000, 13000, 61300, 'ChuyenKhoan', 'DaThanhToan', '2026-11-07 15:50:00', 'DT12', 'TN03'),
    ('HD12', '2026-11-08', 300000, 60000, 36000, 'TienMat', 'DaThanhToan', '2026-11-08 08:50:00', 'DT13', 'TN01'),
    ('HD13', '2026-11-10', 700000, 9000, 70900, 'ChuyenKhoan', 'DaThanhToan', '2026-11-10 09:50:00', 'DT14', 'TN02'),
    ('HD14', '2026-11-11', 100000, 0, 10000, 'TienMat', 'DaThanhToan', '2026-11-11 10:50:00', 'DT15', 'TN03'),
    ('HD15', '2026-11-13', 100000, 9000, 10900, 'ChuyenKhoan', 'DaThanhToan', '2026-11-13 13:50:00', 'DT16', 'TN01'),
    ('HD16', '2026-11-14', 2000000, 0, 200000, 'TienMat', 'DaThanhToan', '2026-11-14 14:50:00', 'DT17', 'TN02'),
    ('HD17', '2026-11-16', 600000, 13000, 61300, 'ChuyenKhoan', 'DaThanhToan', '2026-11-16 15:50:00', 'DT18', 'TN03'),
    ('HD18', '2026-11-17', 300000, 60000, 36000, 'TienMat', 'DaThanhToan', '2026-11-17 08:50:00', 'DT19', 'TN01'),
    ('HD19', '2026-11-19', 700000, 9000, 70900, 'ChuyenKhoan', 'DaThanhToan', '2026-11-19 09:50:00', 'DT20', 'TN02');

-- Đối chiếu hóa đơn thu ngân và trang QR của bệnh nhân.
SELECT h.maPhieuHDTT, p.maLK, b.hoTen, h.tienDichVu, h.tienThuoc,
       h.thueVAT, h.tongThanhToan, h.trangThaiThanhToan
FROM phieu_hoa_don_thanh_toan AS h
JOIN phieu_dieu_tri AS p ON p.maPhieuDT = h.maPhieuDT
JOIN lich_kham AS l ON l.maLK = p.maLK
JOIN benh_nhan AS b ON b.maBN = l.maBN
WHERE h.maPhieuHDTT IN ('HD01', 'HD02')
ORDER BY h.maPhieuHDTT;