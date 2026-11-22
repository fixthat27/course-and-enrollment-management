-- Mật khẩu mặc định là 123456 cho tất cả các tài khoản, hash từ mật khẩu này ra.

-- ==========================================
-- 1. INSERT BẢNG DEPARTMENTS
-- ==========================================
SET IDENTITY_INSERT Departments ON;

INSERT INTO Departments (id, name, email) VALUES
(1, N'Trường Công nghệ Thông tin và Truyền thông', 'soict@hust.edu.vn'),
(2, N'Trường Điện - Điện tử', 'seee@hust.edu.vn'),
(3, N'Khoa Toán - Tin', 'fami@hust.edu.vn'),
(4, N'Viện Vật lý Kỹ thuật', 'sep@hust.edu.vn'),
(5, N'Khoa Ngoại ngữ', NULL); 

SET IDENTITY_INSERT Departments OFF;

-- ==========================================
-- 2. INSERT BẢNG USERS 
-- ==========================================
SET IDENTITY_INSERT Users ON;

INSERT INTO Users (id, email, password_hash, full_name, dob, gender, role, status) VALUES
-- 3 Managers
(1, 'admin.pdt@hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'Nguyễn Văn Quản Trị', '1980-05-15', 'MALE', 'MANAGER', 'ACTIVE'),
(2, 'giaovu.cntt@hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'Trần Thị Thu Hà', '1985-08-20', 'FEMALE', 'MANAGER', 'ACTIVE'),
(3, 'giaovu.dt@hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'Lê Hoàng Nam', '1988-11-02', 'MALE', 'MANAGER', 'ACTIVE'),

-- 5 Lecturers
(4, 'hung.nq@hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'TS. Nguyễn Quốc Hùng', '1978-03-12', 'MALE', 'LECTURER', 'ACTIVE'),
(5, 'lan.pt@hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'PGS.TS. Phạm Thị Lan', '1975-07-25', 'FEMALE', 'LECTURER', 'ACTIVE'),
(6, 'minh.vh@hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'TS. Vũ Hoàng Minh', '1983-01-19', 'MALE', 'LECTURER', 'ACTIVE'),
(7, 'tuan.da@hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'ThS. Đặng Anh Tuấn', '1990-09-30', 'MALE', 'LECTURER', 'ACTIVE'),
(8, 'huong.nt@hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'TS. Ngô Thu Hương', '1982-12-10', 'FEMALE', 'LECTURER', 'INACTIVE'),

-- 7 Students
(9, 'thinh.pd2417200@sis.hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'Phùng Đức Thịnh', '2006-02-11', 'MALE', 'STUDENT', 'ACTIVE'),
(10, 'linh.hp2410102@sis.hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'Hoàng Phương Linh', '2006-09-14', 'FEMALE', 'STUDENT', 'ACTIVE'),
(11, 'bach.nx2315001@sis.hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'Nguyễn Xuân Bách', '2005-02-14', 'MALE', 'STUDENT', 'ACTIVE'),
(12, 'trang.nt2315088@sis.hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'Nguyễn Thùy Trang', '2005-11-05', 'FEMALE', 'STUDENT', 'ACTIVE'),
(13, 'khanh.ld2416300@sis.hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'Lê Duy Khánh', '2006-06-21', 'MALE', 'STUDENT', 'ACTIVE'),
(14, 'quan.pm2214019@sis.hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'Phan Minh Quân', '2004-09-09', 'MALE', 'STUDENT', 'SUSPENDED'),
(15, 'mai.lt2518011@sis.hust.edu.vn', '$2a$10$N9qo8uLOickgx2ZMRZoMyeIjZAgcfl7p92ldGxad68LJZdL17lhWy', N'Lương Tuyết Mai', '2007-01-30', 'FEMALE', 'STUDENT', 'ACTIVE');

SET IDENTITY_INSERT Users OFF;

-- ==========================================
-- 3. INSERT BẢNG MANAGERS
-- ==========================================
INSERT INTO Managers (user_id, manager_code) VALUES
(1, 'MGR001'),
(2, 'MGR002'),
(3, 'MGR003');

-- ==========================================
-- 4. INSERT BẢNG LECTURERS
-- ==========================================
INSERT INTO Lecturers (user_id, lecturer_code, department_id) VALUES
(4, 'GV1001', 1),
(5, 'GV1002', 1),
(6, 'GV2001', 2),
(7, 'GV4001', 4),
(8, 'GV3001', 3);

-- ==========================================
-- 5. INSERT BẢNG STUDENTS
-- ==========================================
INSERT INTO Students (user_id, student_code, department_id, admission_year) VALUES
(9,  '202417200', 1, 2024),
(10, '202410102', 5, 2024),
(11, '202315001', 1, 2023),
(12, '202315088', 2, 2023),
(13, '202416300', 4, 2024),
(14, '202214019', 3, 2022),
(15, '202518011', 1, 2025);

INSERT INTO dbo.Users (email, password_hash, full_name, dob, sex, role, status)
VALUES
    (N'nguyen.an@student.edu.vn', N'$2b$12$sample_hash_student_001', N'Nguyen Van An', '2004-05-12', N'Male', N'Student', N'Undergraduated'),
    (N'tran.binh@student.edu.vn', N'$2b$12$sample_hash_student_002', N'Tran Thi Binh', '2003-11-20', N'Female', N'Student', N'Undergraduated'),
    (N'le.cuong@student.edu.vn', N'$2b$12$sample_hash_student_003', N'Le Minh Cuong', '2004-02-08', N'Male', N'Student', N'Graduated'),
    (N'pham.lan@edu.vn', N'$2b$12$sample_hash_lecturer_001', N'Pham Thi Lan', '1985-07-15', N'Female', N'Lecturer', N'Active'),
    (N'hoang.nam@edu.vn', N'$2b$12$sample_hash_lecturer_002', N'Hoang Quoc Nam', '1980-03-22', N'Male', N'Lecturer', N'Active'),
    (N'admin@edu.vn', N'$2b$12$sample_hash_manager_001', N'Education Manager', '1982-09-10', N'Other', N'Manager', N'Active');

INSERT INTO dbo.StudentEnrollments(course_request_id, class_request_id, status, progress_score, final_score, letter_grade)
VALUES
    (101, 201, 'Verified',  NULL, NULL, NULL),
    (102, 202, 'Verified',  NULL, NULL, NULL),
    (103, 203, 'Studying', 8.00, NULL, NULL),
    (104, 204, 'Studying', 7.50, NULL, NULL),
    (105, 205, 'Studying', 9.00, NULL, NULL),
    (106, 206, 'Completed', 8.50, 9.00, 'A'),
    (107, 207, 'Completed', 7.50, 8.00, 'B+'),
    (108, 208, 'Completed', 6.00, 6.50, 'C+'),
    (109, 209, 'Completed', 4.50, 3.00, 'F'),
    (110, 210, 'Completed', 9.50, 9.75, 'A+'),
    (111, 211, 'Dropped',   NULL, NULL, NULL),
    (112, 212, 'Dropped',   5.00, NULL, NULL);

-- Academic Management Data --
INSERT INTO dbo.Terms (academic_year, semester)
VALUES
(2026, 1),
(2025, 2),
(2025, 3);

INSERT INTO dbo.Courses (course_code, title, description, credits, department_id, status)
VALUES
('IT3011', N'Introduction to Databases', N'Fundamentals of relational databases', 3, 1, N'Active'),
('IT3020', N'Data Structures and Algorithms', N'Core data structures', 4, 1, N'Active'),
('IT4030', N'Software Engineering', N'Software development lifecycle', 3, 2, N'Active');

INSERT INTO dbo.CourseOfferings (course_id, term_id, status)
VALUES
(1, 1, N'Open'),
(2, 1, N'Open'),
(3, 2, N'Open');

INSERT INTO dbo.CourseClasses (offering_id, class_code, lecturer_id, room, day_of_week, start_time, end_time, capacity, status)
VALUES
(1, N'IT3011-01', 4, N'B1-201', 2, '07:00', '09:30', 60, N'Open'),
(2, N'IT3020-01', 5, N'B1-202', 3, '09:45', '12:15', 80, N'Open'),
(3, N'IT4030-01', 4, N'C2-105', 4, '13:00', '15:30', 50, N'Open');

INSERT INTO dbo.LecturersCourseAssignments (lecturer_id, class_id)
VALUES
(4, 1),
(5, 2),
(4, 3);
