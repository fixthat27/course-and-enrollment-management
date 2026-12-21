-- ==================================================
-- MẬT KHẨU MẶC ĐỊNH CHO TẤT CẢ TÀI KHOẢN LÀ: 123456
-- ==================================================

--------------------------------------------------
-- 1. Departments Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.Departments ON;

INSERT INTO dbo.Departments (id, name, email) VALUES
(1, N'Trường Công nghệ Thông tin và Truyền thông', 'soict@hust.edu.vn'),
(2, N'Trường Điện - Điện tử', 'seee@hust.edu.vn'),
(3, N'Khoa Toán - Tin', 'fami@hust.edu.vn'),
(4, N'Viện Vật lý Kỹ thuật', 'sep@hust.edu.vn'),
(5, N'Khoa Ngoại ngữ', NULL);

SET IDENTITY_INSERT dbo.Departments OFF;
GO

--------------------------------------------------
-- 2. Users Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.Users ON;

INSERT INTO dbo.Users (id, email, password_hash, full_name, dob, gender, role, status) VALUES
-- Managers (IDs 1..3)
(1, 'admin.pdt@hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$NNf+PddoWZ2dGxRWvDCVmQ$9fOrJCsy8w4BUYNrNSgThQjunTYpzrTS0QLP7xGA+VU', N'Nguyễn Văn Quản Trị', '1980-05-15', 'Male', 'Manager', 'Active'),
(2, 'giaovu.cntt@hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$VtXfWm/pob0QA8EdKe4ifg$0mggNmguuuUB22t4e3wj84wdOS+ikI91dgrvN7BdLEk', N'Trần Thị Thu Hà', '1985-08-20', 'Female', 'Manager', 'Active'),
(3, 'giaovu.dt@hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$GyX26Xbn4RYQB/jKO3UOvg$TpUe5L/S09ogNTzQJPg76zdntOh5Xa1V4idOYPdbJtc', N'Lê Hoàng Nam', '1988-11-02', 'Male', 'Manager', 'Active'),

-- Lecturers (IDs 4..8)
(4, 'hung.nq@hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$Corqp5X5wz3BtO75of7+gw$KnhRzW2zflovdV/dyRsseL1Ibh6SOsgUZYuFp+KakqI', N'TS. Nguyễn Quốc Hùng', '1978-03-12', 'Male', 'Lecturer', 'Active'),
(5, 'lan.pt@hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$5TQRXIHvn0cHjRIplAWq0g$XLyMg2dqYCDqq0KJY7nfdAzd2wOG2HUTi2L6T8/+ASA', N'PGS.TS. Phạm Thị Lan', '1975-07-25', 'Female', 'Lecturer', 'Active'),
(6, 'minh.vh@hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$M3sGhh0ssh20WxnlV7cj5Q$F3Y7moZVZJBcErTJ5pSr28ntBLNcb1mB0ossWxGL+XE', N'TS. Vũ Hoàng Minh', '1983-01-19', 'Male', 'Lecturer', 'Active'),
(7, 'tuan.da@hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$YDEH+5kn3+UzlEcivCGy/w$aXAmMUdYevrOmUbiPAmAPCcUFOl3nup/Y5ZoIwgY6G8', N'ThS. Đặng Anh Tuấn', '1990-09-30', 'Male', 'Lecturer', 'Active'),
(8, 'huong.nt@hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$bVr1jcIZVYESlSqxuO2rwQ$oNyZAzbfgQQZH9PmcGZ45eUaN7VsBqrZpDuUZgOmIFA', N'TS. Ngô Thu Hương', '1982-12-10', 'Female', 'Lecturer', 'Inactive'),

-- Students (IDs 9..15)
(9,  'thinh.pd2417200@sis.hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$v98UobOVpMQXjtjRYg3wyA$BHlOSyy2FmDTi7j94oGRMGS+V6ZfT7p7R+CMWKbc/Vc', N'Phùng Đức Thịnh', '2006-02-11', 'Male', 'Student', 'Active'),
(10, 'linh.hp2410102@sis.hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$l17ZH8uSBBxwG0m4TCstgg$JwI0nzEs5Crg9E0oJjIvO26IuFy3HuGaoV8Rs2jusYE', N'Hoàng Phương Linh', '2006-09-14', 'Female', 'Student', 'Active'),
(11, 'bach.nx2315001@sis.hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$89/nZ3YapeUe3K9ahtsC6g$/a5YN5aPyZM/CAtAxxgQkCuzkNWzBwJSvD1FJF+jB8k', N'Nguyễn Xuân Bách', '2005-02-14', 'Male', 'Student', 'Active'),
(12, 'trang.nt2315088@sis.hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$LsKLfbdbuXAxe7k7y71pUQ$CSxCIDndO2g/M+kOu8fa5Q79pmMBgGmqKFuU6ESZIx0', N'Nguyễn Thùy Trang', '2005-11-05', 'Female', 'Student', 'Active'),
(13, 'khanh.ld2416300@sis.hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$O4DfmCD9sUyL0wIKxN+iyw$e5L6BAbDYAR9g2pdR0QZnP4VrMAHUfd4cu+sVP8ICBo', N'Lê Duy Khánh', '2006-06-21', 'Male', 'Student', 'Active'),
(14, 'quan.pm2214019@sis.hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$MKE98AT/sULgsqAAdWQGYg$o1oQMF+lWoZMjtTilHfnkgUF0tZOl+46ZgaDadY5eeo', N'Phan Minh Quân', '2004-09-09', 'Male', 'Student', 'Suspended'),
(15, 'mai.lt2518011@sis.hust.edu.vn', '$argon2id$v=19$m=65536,t=3,p=4$afGEuW+cH/c4Pc+WqSAVgQ$iHtxZM0Jro674UQN96xn3aBZsMPfl/cfyliusOw3fRg', N'Lương Tuyết Mai', '2007-01-30', 'Female', 'Student', 'Active');

SET IDENTITY_INSERT dbo.Users OFF;
GO

--------------------------------------------------
-- 3. Managers Seed Data
--------------------------------------------------
INSERT INTO dbo.Managers (id, manager_code) VALUES
(1, 'MGR001'),
(2, 'MGR002'),
(3, 'MGR003');
GO

--------------------------------------------------
-- 4. Lecturers Seed Data
--------------------------------------------------
INSERT INTO dbo.Lecturers (id, lecturer_code, department_id) VALUES
(4, 'GV1001', 1),
(5, 'GV1002', 1),
(6, 'GV2001', 2),
(7, 'GV4001', 4),
(8, 'GV3001', 3);
GO

--------------------------------------------------
-- 5. Students Seed Data
--------------------------------------------------
INSERT INTO dbo.Students (id, student_code, department_id, admission_year, status) VALUES
(9,  '202417200', 1, 2024, 'Undergraduate'),
(10, '202410102', 5, 2024, 'Undergraduate'),
(11, '202315001', 1, 2023, 'Undergraduate'),
(12, '202315088', 2, 2023, 'Undergraduate'),
(13, '202416300', 4, 2024, 'Undergraduate'),
(14, '202214019', 3, 2022, 'Graduate'),
(15, '202518011', 1, 2025, 'Undergraduate');
GO

--------------------------------------------------
-- 6. Terms Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.Terms ON;

INSERT INTO dbo.Terms (id, academic_year, semester) VALUES
(1, 2026, 1),
(2, 2025, 2),
(3, 2025, 3);

SET IDENTITY_INSERT dbo.Terms OFF;
GO

--------------------------------------------------
-- 7. Courses Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.Courses ON;

INSERT INTO dbo.Courses (id, course_code, title, description, credits, department_id, status) VALUES
(1, 'IT3011', N'Cơ sở dữ liệu', N'Kiến thức cơ bản về cơ sở dữ liệu quan hệ và SQL', 3, 1, 'Active'),
(2, 'IT3020', N'Cấu trúc dữ liệu và giải thuật', N'Các cấu trúc dữ liệu và thuật toán cơ bản', 4, 1, 'Active'),
(3, 'IT4030', N'Công nghệ phần mềm', N'Quy trình và phương pháp phát triển phần mềm', 3, 1, 'Active'),
(4, 'EE2010', N'Kỹ thuật điện đại cương', N'Các nguyên lý và mạch điện cơ bản', 3, 2, 'Active'),
(5, 'MI1111', N'Giải tích I', N'Phép tính vi tích phân một biến hàm số', 4, 3, 'Active');

SET IDENTITY_INSERT dbo.Courses OFF;
GO

--------------------------------------------------
-- 8. CourseOfferings Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.CourseOfferings ON;

INSERT INTO dbo.CourseOfferings (id, course_id, term_id, status) VALUES
(1, 1, 1, 'Open'),
(2, 2, 1, 'Open'),
(3, 3, 1, 'Open'),
(4, 4, 1, 'Open'),
(5, 5, 1, 'Open');

SET IDENTITY_INSERT dbo.CourseOfferings OFF;
GO

--------------------------------------------------
-- 9. CourseClasses Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.CourseClasses ON;

INSERT INTO dbo.CourseClasses (id, offering_id, class_code, lecturer_id, room, day_of_week, start_time, end_time, capacity, status) VALUES
(1, 1, 'IT3011-01', 4, 'B1-201', 2, '07:00', '09:30', 60, 'Open'),
(2, 2, 'IT3020-01', 5, 'B1-202', 3, '09:45', '12:15', 80, 'Open'),
(3, 3, 'IT4030-01', 4, 'C2-105', 4, '13:00', '15:30', 50, 'Open'),
(4, 4, 'EE2010-01', 6, 'D3-301', 5, '07:00', '09:30', 70, 'Open'),
(5, 5, 'MI1111-01', 8, 'D9-101', 6, '09:45', '12:15', 100, 'Open');

SET IDENTITY_INSERT dbo.CourseClasses OFF;
GO

--------------------------------------------------
-- 10. LecturersCourseParticipations Seed Data
--------------------------------------------------
INSERT INTO dbo.LecturersCourseParticipations (lecturer_id, course_id) VALUES
(4, 1),
(5, 2),
(4, 3),
(6, 4),
(7, 4),
(8, 5);
GO

--------------------------------------------------
-- 11. StudentCourseRequests Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.StudentCourseRequests ON;

INSERT INTO dbo.StudentCourseRequests (id, student_id, offering_id, status, selected_at, locked_at) VALUES
(1, 9,  1, 'Locked',   '2026-08-01 08:00:00', '2026-08-05 17:00:00'),
(2, 9,  2, 'Locked',   '2026-08-01 08:05:00', '2026-08-05 17:00:00'),
(3, 10, 1, 'Locked',   '2026-08-01 08:10:00', '2026-08-05 17:00:00'),
(4, 11, 1, 'Locked',   '2026-08-01 08:15:00', '2026-08-05 17:00:00'),
(5, 11, 2, 'Locked',   '2026-08-01 08:20:00', '2026-08-05 17:00:00'),
(6, 12, 3, 'Locked',   '2026-08-01 08:30:00', '2026-08-05 17:00:00'),
(7, 13, 4, 'Locked',   '2026-08-01 08:45:00', '2026-08-05 17:00:00'),
(8, 15, 5, 'Locked',   '2026-08-01 09:00:00', '2026-08-05 17:00:00');

SET IDENTITY_INSERT dbo.StudentCourseRequests OFF;
GO

--------------------------------------------------
-- 12. StudentClassRequests Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.StudentClassRequests ON;

INSERT INTO dbo.StudentClassRequests (id, course_request_id, student_id, class_id, status, selected_at, locked_at) VALUES
(1, 1, 9,  1, 'Locked',   '2026-08-06 08:00:00', '2026-08-10 17:00:00'),
(2, 2, 9,  2, 'Locked',   '2026-08-06 08:05:00', '2026-08-10 17:00:00'),
(3, 3, 10, 1, 'Locked',   '2026-08-06 08:10:00', '2026-08-10 17:00:00'),
(4, 4, 11, 1, 'Locked',   '2026-08-06 08:15:00', '2026-08-10 17:00:00'),
(5, 5, 11, 2, 'Locked',   '2026-08-06 08:20:00', '2026-08-10 17:00:00'),
(6, 6, 12, 3, 'Locked',   '2026-08-06 08:30:00', '2026-08-10 17:00:00'),
(7, 7, 13, 4, 'Locked',   '2026-08-06 08:45:00', '2026-08-10 17:00:00'),
(8, 8, 15, 5, 'Locked',   '2026-08-06 09:00:00', '2026-08-10 17:00:00');

SET IDENTITY_INSERT dbo.StudentClassRequests OFF;
GO

--------------------------------------------------
-- 13. StudentEnrollments Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.StudentEnrollments ON;

INSERT INTO dbo.StudentEnrollments (id, course_request_id, class_request_id, status, progress_score, final_score, letter_grade) VALUES
(1, 1, 1, 'Studying',  8.50, NULL, NULL),
(2, 2, 2, 'Studying',  7.00, NULL, NULL),
(3, 3, 3, 'Completed', 8.50, 9.00, 'A'),
(4, 4, 4, 'Completed', 9.00, 9.50, 'A+'),
(5, 5, 5, 'Completed', 7.50, 8.00, 'B+'),
(6, 6, 6, 'Verified',  NULL, NULL, NULL),
(7, 7, 7, 'Dropped',   4.00, NULL, NULL),
(8, 8, 8, 'Verified',  NULL, NULL, NULL);

SET IDENTITY_INSERT dbo.StudentEnrollments OFF;
GO

-- Update sang dạng hash Argon2
UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$NNf+PddoWZ2dGxRWvDCVmQ$9fOrJCsy8w4BUYNrNSgThQjunTYpzrTS0QLP7xGA+VU'
WHERE id = 1 AND email = 'admin.pdt@hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$VtXfWm/pob0QA8EdKe4ifg$0mggNmguuuUB22t4e3wj84wdOS+ikI91dgrvN7BdLEk'
WHERE id = 2 AND email = 'giaovu.cntt@hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$GyX26Xbn4RYQB/jKO3UOvg$TpUe5L/S09ogNTzQJPg76zdntOh5Xa1V4idOYPdbJtc'
WHERE id = 3 AND email = 'giaovu.dt@hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$Corqp5X5wz3BtO75of7+gw$KnhRzW2zflovdV/dyRsseL1Ibh6SOsgUZYuFp+KakqI'
WHERE id = 4 AND email = 'hung.nq@hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$5TQRXIHvn0cHjRIplAWq0g$XLyMg2dqYCDqq0KJY7nfdAzd2wOG2HUTi2L6T8/+ASA'
WHERE id = 5 AND email = 'lan.pt@hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$M3sGhh0ssh20WxnlV7cj5Q$F3Y7moZVZJBcErTJ5pSr28ntBLNcb1mB0ossWxGL+XE'
WHERE id = 6 AND email = 'minh.vh@hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$YDEH+5kn3+UzlEcivCGy/w$aXAmMUdYevrOmUbiPAmAPCcUFOl3nup/Y5ZoIwgY6G8'
WHERE id = 7 AND email = 'tuan.da@hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$bVr1jcIZVYESlSqxuO2rwQ$oNyZAzbfgQQZH9PmcGZ45eUaN7VsBqrZpDuUZgOmIFA'
WHERE id = 8 AND email = 'huong.nt@hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$v98UobOVpMQXjtjRYg3wyA$BHlOSyy2FmDTi7j94oGRMGS+V6ZfT7p7R+CMWKbc/Vc'
WHERE id = 9 AND email = 'thinh.pd2417200@sis.hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$l17ZH8uSBBxwG0m4TCstgg$JwI0nzEs5Crg9E0oJjIvO26IuFy3HuGaoV8Rs2jusYE'
WHERE id = 10 AND email = 'linh.hp2410102@sis.hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$89/nZ3YapeUe3K9ahtsC6g$/a5YN5aPyZM/CAtAxxgQkCuzkNWzBwJSvD1FJF+jB8k'
WHERE id = 11 AND email = 'bach.nx2315001@sis.hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$LsKLfbdbuXAxe7k7y71pUQ$CSxCIDndO2g/M+kOu8fa5Q79pmMBgGmqKFuU6ESZIx0'
WHERE id = 12 AND email = 'trang.nt2315088@sis.hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$O4DfmCD9sUyL0wIKxN+iyw$e5L6BAbDYAR9g2pdR0QZnP4VrMAHUfd4cu+sVP8ICBo'
WHERE id = 13 AND email = 'khanh.ld2416300@sis.hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$MKE98AT/sULgsqAAdWQGYg$o1oQMF+lWoZMjtTilHfnkgUF0tZOl+46ZgaDadY5eeo'
WHERE id = 14 AND email = 'quan.pm2214019@sis.hust.edu.vn';

UPDATE dbo.Users
SET password_hash = '$argon2id$v=19$m=65536,t=3,p=4$afGEuW+cH/c4Pc+WqSAVgQ$iHtxZM0Jro674UQN96xn3aBZsMPfl/cfyliusOw3fRg'
WHERE id = 15 AND email = 'mai.lt2518011@sis.hust.edu.vn';
GO
