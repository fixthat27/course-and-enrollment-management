-- 1. Filtered Unique Index cho Departments(email):
-- Đảm bảo các Khoa nếu có email thì không được trùng nhau, nhưng vẫn cho phép nhiều Khoa có email = NULL
CREATE UNIQUE NONCLUSTERED INDEX UX_Departments_Email_NotNull 
ON Departments(email)
WHERE email IS NOT NULL;

-- 2. Index cho Foreign Key trên bảng Students (Tối ưu JOIN với Departments & lọc SV theo khoa)
CREATE NONCLUSTERED INDEX IX_Students_DepartmentId 
ON Students(department_id)
INCLUDE (student_code, admission_year);

-- 3. Index cho Foreign Key trên bảng Lecturers (Tối ưu JOIN với Departments & lọc GV theo khoa)
CREATE NONCLUSTERED INDEX IX_Lecturers_DepartmentId 
ON Lecturers(department_id)
INCLUDE (lecturer_code);

-- 4. Index lọc sinh viên theo năm nhập học (Phục vụ thống kê và mở đợt đăng ký theo khóa)
CREATE NONCLUSTERED INDEX IX_Students_AdmissionYear 
ON Students(admission_year)
INCLUDE (student_code, department_id);

-- 5. Composite Index cho Users theo role và status (Tối ưu trang quản trị tài khoản & phân quyền)
CREATE NONCLUSTERED INDEX IX_Users_Role_Status 
ON Users(role, status)
INCLUDE (full_name, email);

-- 6. Index tìm kiếm theo họ tên người dùng (Tối ưu truy vấn ORDER BY full_name hoặc LIKE N'Nguyễn%')
CREATE NONCLUSTERED INDEX IX_Users_FullName 
ON Users(full_name)
INCLUDE (email, role, status);
-- 03. Additional indexes for StudentEnrollments
-- Run after constraints.sql.
-- PK_StudentEnrollments already creates a unique clustered index on id.
-- UQ_Enrollment_CourseRequest and UQ_Enrollment_ClassRequest
-- already create unique nonclustered indexes on their columns.
-- Do NOT duplicate them with CREATE INDEX.

-- Optional: enable only when real queries frequently filter by status
-- and query plans show an improvement.
-- CREATE NONCLUSTERED INDEX IX_Enrollment_Status
--     ON dbo.StudentEnrollments(status);
-- GO

-- No additional index is required for the baseline design.
