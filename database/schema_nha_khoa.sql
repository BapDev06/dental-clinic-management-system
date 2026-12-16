-- database/schema_nha_khoa.sql — Tạo cơ sở dữ liệu MySQL và 17 bảng nghiệp vụ cùng các ràng buộc dữ liệu.

CREATE DATABASE IF NOT EXISTS dental_clinic_db 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE dental_clinic_db;

-- 1. Bảng Bệnh nhân
CREATE TABLE benh_nhan (
    maBN VARCHAR(20) PRIMARY KEY,
    hoTen VARCHAR(100) NOT NULL,
    gioiTinh VARCHAR(10),
    diaChi VARCHAR(255),
    SDT VARCHAR(15),
    email VARCHAR(100),
    ngaySinh DATE
);

-- 2. Bảng Nhân viên (Lớp cha)
CREATE TABLE nhan_vien (
    maNV VARCHAR(20) PRIMARY KEY,
    hoTen VARCHAR(100) NOT NULL,
    gioiTinh VARCHAR(10),
    diaChi VARCHAR(255),
    SDT VARCHAR(15),
    email VARCHAR(100),
    ngaySinh DATE,
    ngayVaoLam DATE
);

-- 3. Các bảng kế thừa từ Nhân viên
CREATE TABLE quan_ly (
    maNV VARCHAR(20) PRIMARY KEY,
    ngayBoNhiem DATE,
    -- ON DELETE CASCADE khi dữ liệu bảng cha bị xóa thì bảng con cũng bị xóa
    FOREIGN KEY (maNV) REFERENCES nhan_vien(maNV) ON DELETE CASCADE 
);

CREATE TABLE thu_ngan (
    maNV VARCHAR(20) PRIMARY KEY,
    caLamViec VARCHAR(50),
    FOREIGN KEY (maNV) REFERENCES nhan_vien(maNV) ON DELETE CASCADE
);

CREATE TABLE bac_si (
    maNV VARCHAR(20) PRIMARY KEY,
    bangCap VARCHAR(100),
    kinhNghiem INT,
    FOREIGN KEY (maNV) REFERENCES nhan_vien(maNV) ON DELETE CASCADE
);

-- 4. Bảng Tài khoản
CREATE TABLE tai_khoan (
    maTK VARCHAR(20) PRIMARY KEY,
    -- UNIQUE: Giá trị không được trùng với bản ghi khác
    tenTK VARCHAR(50) NOT NULL UNIQUE,
    matKhau VARCHAR(255) NOT NULL,
    vaiTro VARCHAR(30) NOT NULL,
    maBN VARCHAR(20) NULL UNIQUE,
    maNV VARCHAR(20) NULL UNIQUE,
    FOREIGN KEY (maBN) REFERENCES benh_nhan(maBN),
    FOREIGN KEY (maNV) REFERENCES nhan_vien(maNV),
    -- Đảm bảo tài khoản chỉ thuộc về 1 bệnh nhân HOẶC 1 nhân viên
    CONSTRAINT chk_chu_so_huu CHECK (
        (maBN IS NOT NULL AND maNV IS NULL) OR 
        (maBN IS NULL AND maNV IS NOT NULL)
    )
);

-- 5. Bảng Dịch vụ
CREATE TABLE dich_vu (
    maDV VARCHAR(20) PRIMARY KEY,
    tenDichVu VARCHAR(150) NOT NULL,
    chiPhi DECIMAL(12, 2) NOT NULL DEFAULT 0
);

-- 6. Bảng Thuốc
CREATE TABLE thuoc (
    maThuoc VARCHAR(20) PRIMARY KEY,
    tenThuoc VARCHAR(150) NOT NULL,
    donViTinh VARCHAR(30),
    donGia DECIMAL(12, 2) NOT NULL DEFAULT 0,
    hanSuDung DATE,
    duocPhepKe BOOLEAN DEFAULT TRUE
);

-- 7. Bảng Lịch khám
CREATE TABLE lich_kham (
    maLK VARCHAR(20) PRIMARY KEY,
    ngayKham DATE NOT NULL,
    gioKham TIME NOT NULL,
    trangThai ENUM('CHO_XAC_NHAN', 'DA_XAC_NHAN', 'CHO_KHAM', 'DANG_KHAM', 'DA_KHAM', 'DA_HUY') NOT NULL DEFAULT 'CHO_XAC_NHAN',
    maBN VARCHAR(20) NOT NULL,
    maThuNgan VARCHAR(20) NULL,
    FOREIGN KEY (maBN) REFERENCES benh_nhan(maBN),
    FOREIGN KEY (maThuNgan) REFERENCES thu_ngan(maNV)
);

-- 8. Bảng liên kết Lịch khám - Dịch vụ (Quan hệ N-N)
CREATE TABLE lich_kham_dich_vu (
    maLK VARCHAR(20) NOT NULL,
    maDV VARCHAR(20) NOT NULL,
    PRIMARY KEY (maLK, maDV),
    FOREIGN KEY (maLK) REFERENCES lich_kham(maLK) ON DELETE CASCADE,
    FOREIGN KEY (maDV) REFERENCES dich_vu(maDV)
);

-- 9. Bảng liên kết Lịch khám - Bác sĩ (Quan hệ N-N)
CREATE TABLE lich_kham_bac_si (
    maLK VARCHAR(20) NOT NULL,
    maBS VARCHAR(20) NOT NULL,
    PRIMARY KEY (maLK, maBS),
    FOREIGN KEY (maLK) REFERENCES lich_kham(maLK) ON DELETE CASCADE,
    FOREIGN KEY (maBS) REFERENCES bac_si(maNV)
);

-- 10. Bảng Thông báo xác nhận
CREATE TABLE thong_bao_xac_nhan (
    maTB VARCHAR(20) PRIMARY KEY,
    noiDung TEXT NOT NULL,
    kenhGui VARCHAR(50),
    ngayGui DATE,
    maLK VARCHAR(20) NOT NULL UNIQUE,
    FOREIGN KEY (maLK) REFERENCES lich_kham(maLK) ON DELETE CASCADE
);

-- 11. Bảng Phiếu điều trị
CREATE TABLE phieu_dieu_tri (
    maPhieuDT VARCHAR(20) PRIMARY KEY,
    chanDoan TEXT,
    huongDieuTri TEXT,
    ghiChu TEXT NULL,
    maLK VARCHAR(20) NOT NULL UNIQUE,
    maBS VARCHAR(20) NOT NULL,
    FOREIGN KEY (maLK) REFERENCES lich_kham(maLK),
    FOREIGN KEY (maBS) REFERENCES bac_si(maNV)
);

-- 12. Bảng Chi tiết điều trị (Quan hệ N-N giữa Phiếu điều trị và Dịch vụ)
CREATE TABLE chi_tiet_dieu_tri (
    maPhieuDT VARCHAR(20),
    maDV VARCHAR(20),
    soLuong INT NOT NULL DEFAULT 1,
    donGiaApDung DECIMAL(12, 2) NOT NULL,
    ghiChu TEXT NULL,
    PRIMARY KEY (maPhieuDT, maDV),
    FOREIGN KEY (maPhieuDT) REFERENCES phieu_dieu_tri(maPhieuDT) ON DELETE CASCADE,
    FOREIGN KEY (maDV) REFERENCES dich_vu(maDV)
);

-- 13. Bảng Phiếu kê thuốc
CREATE TABLE phieu_ke_thuoc (
    maPhieuKT VARCHAR(20) PRIMARY KEY,
    ngayKe DATE NOT NULL,
    loiDan TEXT,
    maPhieuDT VARCHAR(20) NOT NULL UNIQUE,
    maBS VARCHAR(20) NOT NULL,
    FOREIGN KEY (maPhieuDT) REFERENCES phieu_dieu_tri(maPhieuDT) ON DELETE CASCADE,
    FOREIGN KEY (maBS) REFERENCES bac_si(maNV)
);

-- 14. Bảng Chi tiết kê thuốc (Quan hệ hợp thành từ Phiếu kê thuốc và Thuốc)
CREATE TABLE chi_tiet_ke_thuoc (
    maPhieuKT VARCHAR(20),
    maThuoc VARCHAR(20),
    lieuDung INT NOT NULL,
    donViLieuDung VARCHAR(30),
    soNgay INT NOT NULL,
    soLuongCap INT NOT NULL,
    donGiaApDung DECIMAL(12, 2) NOT NULL,
    PRIMARY KEY (maPhieuKT, maThuoc),
    FOREIGN KEY (maPhieuKT) REFERENCES phieu_ke_thuoc(maPhieuKT) ON DELETE CASCADE,
    FOREIGN KEY (maThuoc) REFERENCES thuoc(maThuoc)
);

-- 15. Bảng Phiếu hóa đơn thanh toán
CREATE TABLE phieu_hoa_don_thanh_toan (
    maPhieuHDTT VARCHAR(20) PRIMARY KEY,
    ngayLap DATE NOT NULL,
    tienDichVu DECIMAL(12, 2) NOT NULL DEFAULT 0,
    tienThuoc DECIMAL(12, 2) NOT NULL DEFAULT 0,
    thueVAT DECIMAL(12, 2) NOT NULL DEFAULT 0,
    tongThanhToan DECIMAL(13, 2) GENERATED ALWAYS AS (tienDichVu + tienThuoc + thueVAT) STORED,
    phuongThucThanhToan ENUM('TienMat', 'ChuyenKhoan'),
    trangThaiThanhToan ENUM('ChuaThanhToan', 'DaThanhToan') NOT NULL DEFAULT 'ChuaThanhToan',
    thoiDiemThanhToan DATETIME NULL,
    maPhieuDT VARCHAR(20) NOT NULL UNIQUE,
    maThuNgan VARCHAR(20) NOT NULL,
    CONSTRAINT chk_hoa_don_thanh_toan CHECK (
        (trangThaiThanhToan = 'ChuaThanhToan' AND thoiDiemThanhToan IS NULL)
        OR (trangThaiThanhToan = 'DaThanhToan'
            AND phuongThucThanhToan IS NOT NULL AND thoiDiemThanhToan IS NOT NULL)
    ),
    FOREIGN KEY (maPhieuDT) REFERENCES phieu_dieu_tri(maPhieuDT),
    FOREIGN KEY (maThuNgan) REFERENCES thu_ngan(maNV)
);

SHOW TABLES;