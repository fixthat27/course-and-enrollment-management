-- ==================================================
-- Default password for demo accounts: 123456
-- ==================================================

--------------------------------------------------
-- 1. Departments Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.Departments ON;

INSERT INTO dbo.Departments (id, name, email) VALUES
(1, N'School of Information and Communication Technology', 'soict@example.org'),
(2, N'School of Electrical and Electronic Engineering', 'seee@example.org'),
(3, N'Department of Mathematics and Informatics', 'fami@example.org'),
(4, N'Institute of Engineering Physics', 'sep@example.org'),
(5, N'Department of Foreign Languages', NULL);

SET IDENTITY_INSERT dbo.Departments OFF;
GO

--------------------------------------------------
-- 2. Users Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.Users ON;

INSERT INTO dbo.Users (id, email, password_hash, full_name, dob, gender, role, status) VALUES
-- Managers (IDs 1..3)
(1, 'demo1@example.org', '$argon2id$v=19$m=65536,t=3,p=4$NNf+PddoWZ2dGxRWvDCVmQ$9fOrJCsy8w4BUYNrNSgThQjunTYpzrTS0QLP7xGA+VU', N'Oliver Bennett', '1980-05-15', 'Male', 'Manager', 'Active'),
(2, 'demo2@example.org', '$argon2id$v=19$m=65536,t=3,p=4$VtXfWm/pob0QA8EdKe4ifg$0mggNmguuuUB22t4e3wj84wdOS+ikI91dgrvN7BdLEk', N'Trần Hải Yến', '1985-08-20', 'Female', 'Manager', 'Active'),
(3, 'demo3@example.org', '$argon2id$v=19$m=65536,t=3,p=4$GyX26Xbn4RYQB/jKO3UOvg$TpUe5L/S09ogNTzQJPg76zdntOh5Xa1V4idOYPdbJtc', N'Ethan Morris', '1988-11-02', 'Male', 'Manager', 'Active'),

-- Lecturers (IDs 4..8)
(4, 'demo4@example.org', '$argon2id$v=19$m=65536,t=3,p=4$Corqp5X5wz3BtO75of7+gw$KnhRzW2zflovdV/dyRsseL1Ibh6SOsgUZYuFp+KakqI', N'Nguyễn Đức Khang', '1978-03-12', 'Male', 'Lecturer', 'Active'),
(5, 'demo5@example.org', '$argon2id$v=19$m=65536,t=3,p=4$5TQRXIHvn0cHjRIplAWq0g$XLyMg2dqYCDqq0KJY7nfdAzd2wOG2HUTi2L6T8/+ASA', N'Lê Thu Hằng', '1975-07-25', 'Female', 'Lecturer', 'Active'),
(6, 'demo6@example.org', '$argon2id$v=19$m=65536,t=3,p=4$M3sGhh0ssh20WxnlV7cj5Q$F3Y7moZVZJBcErTJ5pSr28ntBLNcb1mB0ossWxGL+XE', N'Trần Minh Hải', '1983-01-19', 'Male', 'Lecturer', 'Active'),
(7, 'demo7@example.org', '$argon2id$v=19$m=65536,t=3,p=4$YDEH+5kn3+UzlEcivCGy/w$aXAmMUdYevrOmUbiPAmAPCcUFOl3nup/Y5ZoIwgY6G8', N'Đặng Anh Quân', '1990-09-30', 'Male', 'Lecturer', 'Active'),
(8, 'demo8@example.org', '$argon2id$v=19$m=65536,t=3,p=4$bVr1jcIZVYESlSqxuO2rwQ$oNyZAzbfgQQZH9PmcGZ45eUaN7VsBqrZpDuUZgOmIFA', N'Vũ Ngọc Mai', '1982-12-10', 'Female', 'Lecturer', 'Inactive'),

-- Students (IDs 9..15)
(9,  'demo9@example.org', '$argon2id$v=19$m=65536,t=3,p=4$v98UobOVpMQXjtjRYg3wyA$BHlOSyy2FmDTi7j94oGRMGS+V6ZfT7p7R+CMWKbc/Vc', N'Trần Khánh Duy', '2006-02-11', 'Male', 'Student', 'Active'),
(10, 'demo10@example.org', '$argon2id$v=19$m=65536,t=3,p=4$l17ZH8uSBBxwG0m4TCstgg$JwI0nzEs5Crg9E0oJjIvO26IuFy3HuGaoV8Rs2jusYE', N'Nguyễn Minh Châu', '2006-09-14', 'Female', 'Student', 'Active'),
(11, 'demo11@example.org', '$argon2id$v=19$m=65536,t=3,p=4$89/nZ3YapeUe3K9ahtsC6g$/a5YN5aPyZM/CAtAxxgQkCuzkNWzBwJSvD1FJF+jB8k', N'Đỗ Quang Huy', '2005-02-14', 'Male', 'Student', 'Active'),
(12, 'demo12@example.org', '$argon2id$v=19$m=65536,t=3,p=4$LsKLfbdbuXAxe7k7y71pUQ$CSxCIDndO2g/M+kOu8fa5Q79pmMBgGmqKFuU6ESZIx0', N'Lê Hoài An', '2005-11-05', 'Female', 'Student', 'Active'),
(13, 'demo13@example.org', '$argon2id$v=19$m=65536,t=3,p=4$O4DfmCD9sUyL0wIKxN+iyw$e5L6BAbDYAR9g2pdR0QZnP4VrMAHUfd4cu+sVP8ICBo', N'Phạm Nhật Minh', '2006-06-21', 'Male', 'Student', 'Active'),
(14, 'demo14@example.org', '$argon2id$v=19$m=65536,t=3,p=4$MKE98AT/sULgsqAAdWQGYg$o1oQMF+lWoZMjtTilHfnkgUF0tZOl+46ZgaDadY5eeo', N'Bùi Anh Tú', '2004-09-09', 'Male', 'Student', 'Suspended'),
(15, 'demo15@example.org', '$argon2id$v=19$m=65536,t=3,p=4$afGEuW+cH/c4Pc+WqSAVgQ$iHtxZM0Jro674UQN96xn3aBZsMPfl/cfyliusOw3fRg', N'Vũ Thanh Hà', '2007-01-30', 'Female', 'Student', 'Active');

-- Stable synthetic IDs for additional students and an active lecturer with no classes.
INSERT dbo.Users (id,email,password_hash,full_name,role)
SELECT person.id, CONCAT('demo',person.id,'@example.org'), u.password_hash, person.full_name,
       CASE WHEN person.id = 46 THEN 'Lecturer' ELSE 'Student' END
FROM (VALUES
    (16, N'Ngô Thảo Linh'),
    (17, N'Trịnh Hải Nam'),
    (18, N'Phạm Gia Hân'),
    (19, N'Lý Tuấn Kiệt'),
    (20, N'Nguyễn Khánh Vy'),
    (21, N'Trần Đức Hiếu'),
    (22, N'Đinh Thu Trang'),
    (23, N'Lê Duy Khánh'),
    (24, N'Đặng Trà My'),
    (25, N'Bùi Minh Triết'),
    (26, N'Phan Ngọc Diệp'),
    (27, N'Võ Quốc Bảo'),
    (28, N'Đỗ Phương Anh'),
    (29, N'Nguyễn Hoàng Lâm'),
    (30, N'Trần Thùy Dương'),
    (31, N'Vũ Nhật Long'),
    (32, N'Phạm Thanh Trúc'),
    (33, N'Lê Anh Khoa'),
    (34, N'Đinh Kim Ngân'),
    (35, N'Bùi Hải Đăng'),
    (36, N'Đỗ Hà Phương'),
    (37, N'Trịnh Đức Anh'),
    (38, N'Ngô Quỳnh Chi'),
    (39, N'Nguyễn Quang Vinh'),
    (40, N'Võ Minh Thư'),
    (41, N'Phan Thành Đạt'),
    (42, N'Trần Bảo Ngọc'),
    (43, N'Đặng Khôi Nguyên'),
    (44, N'Lê Mai Anh'),
    (45, N'Hoàng Khánh Linh'),
    (46, N'Phạm Việt Phương')
) AS person(id, full_name)
CROSS JOIN dbo.Users u WHERE u.id = 9;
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
(8, 'GV3001', 3),
(46, 'GV3002', NULL);
GO

--------------------------------------------------
-- 5. Students Seed Data
--------------------------------------------------
INSERT INTO dbo.Students (id, student_code, department_id, admission_year, status) VALUES
(9,  'SV9', 1, 2024, 'Undergraduate'),
(10, 'SV10', 5, 2024, 'Undergraduate'),
(11, 'SV11', 1, 2023, 'Undergraduate'),
(12, 'SV12', 2, 2023, 'Undergraduate'),
(13, 'SV13', 4, 2024, 'Undergraduate'),
(14, 'SV14', 3, 2022, 'Graduate'),
(15, 'SV15', 1, 2025, 'Undergraduate');
GO

INSERT dbo.Students (id,student_code,department_id,admission_year)
SELECT id, CONCAT('SV',id), CASE WHEN id <> 45 THEN id % 5 + 1 END, 2024
FROM dbo.Users WHERE id BETWEEN 16 AND 45;
GO

--------------------------------------------------
-- 6. Terms Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.Terms ON;

DECLARE @now DATETIME2 = SYSUTCDATETIME();
INSERT INTO dbo.Terms (id, academic_year, semester, is_current, course_reg_start, course_reg_end, class_reg_start, class_reg_end) VALUES
(1, 2026, 1, 1, DATEADD(day,-7,@now), DATEADD(day,7,@now), DATEADD(day,-2,@now), DATEADD(day,14,@now)),
(2, 2025, 2, 0, NULL, NULL, NULL, NULL),
(3, 2025, 3, 0, NULL, NULL, NULL, NULL);

SET IDENTITY_INSERT dbo.Terms OFF;
GO

--------------------------------------------------
-- 7. Courses Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.Courses ON;

INSERT INTO dbo.Courses (id, course_code, title, description, credits, department_id, status, progress_weight, final_weight) VALUES
(1, 'IT3011', N'Database Systems', N'Relational database concepts and SQL', 3, 1, 'Active', 0.40, 0.60),
(2, 'IT3020', N'Data Structures and Algorithms', N'Fundamental data structures and algorithms', 4, 1, 'Active', 0.40, 0.60),
(3, 'IT4030', N'Software Engineering', N'Software development processes and methods', 3, 1, 'Active', 0.40, 0.60),
(4, 'EE2010', N'Introduction to Electrical Engineering', N'Electrical principles and basic circuits', 3, 2, 'Active', 0.40, 0.60),
(5, 'MI1111', N'Calculus I', N'Single-variable differential and integral calculus', 4, 3, 'Active', 0.40, 0.60);

INSERT dbo.Courses (id, course_code, title, credits, department_id, status, progress_weight, final_weight) VALUES
(6, 'LAB6', N'Electrical Measurements Laboratory', 3, 2, 'Active', 0.30, 0.70),
(7, 'MI2030', N'Scientific Computing Laboratory', 3, 3, 'Active', 0.30, 0.70),
(8, 'PH2020', N'Optics Laboratory', 3, 4, 'Active', 0.30, 0.70),
(9, 'FL2030', N'Technical English Writing Laboratory', 3, 5, 'Active', 0.30, 0.70),
(10, 'LAB10', N'Discrete Mathematics', 3, 1, 'Active', 0.30, 0.70),
(11, 'EE2020', N'Analog Circuits', 3, 2, 'Active', 0.30, 0.70),
(12, 'MI1124E', N'Calculus II', 3, 3, 'Active', 0.30, 0.70),
(13, 'PH1110E', N'Fundamentals of Physics', 3, 4, 'Active', 0.30, 0.70),
(14, 'FL2010', N'Academic English', 3, 5, 'Active', 0.30, 0.70),
(15, 'LAB15', N'Operating Systems', 3, 1, 'Active', 0.30, 0.70),
(16, 'LAB16', N'Embedded Systems', 3, 2, 'Active', 0.30, 0.70),
(17, 'MI1134E', N'Differential Equations and Series', 3, 3, 'Active', 0.30, 0.70),
(18, 'PH2030', N'Semiconductor Physics', 3, 4, 'Active', 0.30, 0.70),
(19, 'FL2020', N'Technical Translation', 3, 5, 'Active', 0.30, 0.70),
(20, 'LAB20', N'Object-Oriented Programming', 3, 1, 'Inactive', 0.30, 0.70);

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

INSERT dbo.CourseOfferings (id,course_id,term_id,status)
SELECT id, id, 1, CASE WHEN id = 20 THEN 'Closed' ELSE 'Open' END FROM dbo.Courses WHERE id >= 6
UNION ALL SELECT id + 15, id, 2, 'Closed' FROM dbo.Courses WHERE id >= 6
UNION ALL SELECT id + 30, id, 3, 'Closed' FROM dbo.Courses WHERE id BETWEEN 6 AND 10;
SET IDENTITY_INSERT dbo.CourseOfferings OFF;
GO

--------------------------------------------------
-- 9. LecturersCourseParticipations Seed Data
--------------------------------------------------
INSERT INTO dbo.LecturersCourseParticipations (lecturer_id, course_id) VALUES
(4, 1),
(5, 2),
(4, 3),
(6, 4),
(7, 4),
(8, 5), (6, 5), (46, 5);
INSERT dbo.LecturersCourseParticipations (lecturer_id,course_id)
SELECT l.id,c.id FROM dbo.Lecturers l CROSS JOIN dbo.Courses c
WHERE l.id IN (4,5) AND c.id >= 6;
GO

--------------------------------------------------
-- 10. CourseClasses Seed Data
--------------------------------------------------
SET IDENTITY_INSERT dbo.CourseClasses ON;

INSERT INTO dbo.CourseClasses (id, offering_id, class_code, lecturer_id, room, day_of_week, start_time, end_time, capacity, status) VALUES
(1, 1, 'IT3011-01', 4, 'B1-201', 2, '07:00', '09:30', 60, 'Open'),
(2, 2, 'IT3020-01', 5, 'B1-202', 3, '09:45', '12:15', 80, 'Open'),
(3, 3, 'IT4030-01', 4, 'C2-105', 4, '13:00', '15:30', 50, 'Open'),
(4, 4, 'EE2010-01', 6, 'D3-301', 5, '07:00', '09:30', 70, 'Open'),
(5, 5, 'MI1111-01', 6, 'D9-101', 6, '09:45', '12:15', 100, 'Open');

-- 41: empty, 42: one seat left, 43: full. All belong to the same offering.
INSERT dbo.CourseClasses (id,offering_id,class_code,lecturer_id,room,day_of_week,start_time,end_time,capacity,status)
VALUES (41,1,'IT3011-02',4,'B1-201',3,'07:00','09:00',25,'Open'),
       (42,1,'IT3011-03',4,'B1-201',4,'07:00','09:00',2,'Open'),
       (43,1,'IT3011-04',4,'B1-201',5,'07:00','09:00',1,'Open'),
       (44,1,'IT3011-05',4,'B1-201',6,'07:00','09:00',20,'Closed'),
       -- IT3011-01 ends at 09:30. Only the first of these two sections overlaps it.
       (45,2,'IT3020-02',5,'B1-202',2,'08:00','09:30',30,'Open'),
       (46,2,'IT3020-03',5,'B1-202',2,'09:30','11:00',30,'Open');
INSERT dbo.CourseClasses (id,offering_id,class_code,lecturer_id,room,day_of_week,start_time,end_time,capacity,status)
SELECT o.id, o.id, CONCAT('LAB-', o.id), 5, location.room,
       o.course_id % 7 + 1, '15:30', '17:00', 50, o.status
FROM dbo.CourseOfferings o
JOIN (VALUES
    (6,'C1-204'), (7,'D3-302'), (8,'D9-203'), (9,'D4-305'), (10,'B1-303'),
    (11,'C1-206'), (12,'D3-401'), (13,'D9-205'), (14,'D4-307'), (15,'B1-405'),
    (16,'C1-308'), (17,'D3-403'), (18,'D9-304'), (19,'D4-402'), (20,'B1-407')
) AS location(course_id, room) ON location.course_id = o.course_id
WHERE o.id BETWEEN 6 AND 40;
SET IDENTITY_INSERT dbo.CourseClasses OFF;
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

DECLARE @now DATETIME2 = SYSUTCDATETIME();
INSERT dbo.StudentCourseRequests (id,student_id,offering_id,status,selected_at,locked_at)
VALUES (9,16,1,'Locked',@now,@now), (10,17,1,'Locked',@now,@now),
       (11,18,1,'Locked',@now,@now), (12,19,1,'Locked',@now,@now),
       (13,20,1,'Selected',@now,NULL), (14,9,3,'Selected',@now,NULL),
       (15,9,4,'Locked',@now,@now), (16,9,5,'Locked',@now,@now);
-- Four different courses per student in a previous term. Student 45 has no requests.
INSERT dbo.StudentCourseRequests (id,student_id,offering_id,status,selected_at,locked_at)
SELECT 100 + (s.id - 16) * 4 + o.id - 21,s.id,o.id,'Locked','20250201','20250202'
FROM dbo.Students s CROSS JOIN dbo.CourseOfferings o
WHERE s.id BETWEEN 16 AND 44 AND o.id BETWEEN 21 AND 24;
INSERT dbo.StudentCourseRequests (id,student_id,offering_id,status,selected_at,locked_at)
VALUES (300,16,36,'Locked','20250601','20250602');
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

DECLARE @now DATETIME2 = SYSUTCDATETIME();
INSERT dbo.StudentClassRequests (id,course_request_id,student_id,class_id,status,selected_at,locked_at)
VALUES (9,9,16,42,'Locked',@now,@now), (10,10,17,43,'Locked',@now,@now),
       (11,11,18,41,'Selected',@now,NULL), (16,16,9,5,'Selected',@now,NULL);
INSERT dbo.StudentClassRequests (id,course_request_id,student_id,class_id,status,selected_at,locked_at)
SELECT id,id,student_id,offering_id,'Locked',DATEADD(day,1,locked_at),DATEADD(day,2,locked_at)
FROM dbo.StudentCourseRequests WHERE id >= 100;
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
(4, 4, 4, 'Completed', 9.00, 9.50, 'A'),
(5, 5, 5, 'Completed', 7.50, 8.00, 'B'),
(6, 6, 6, 'Verified',  NULL, NULL, NULL),
(7, 7, 7, 'Dropped',   4.00, NULL, NULL),
(8, 8, 8, 'Verified',  NULL, NULL, NULL);

INSERT dbo.StudentEnrollments (id,course_request_id,class_request_id,status)
VALUES (9,9,9,'Verified'), (10,10,10,'Verified');
-- Provide valid Completed rows even before the grade trigger is installed.
INSERT dbo.StudentEnrollments (id,course_request_id,class_request_id,status,progress_score,final_score,letter_grade)
SELECT r.id,r.course_request_id,r.id,'Completed',g.score,g.score,g.letter
FROM dbo.StudentClassRequests r
JOIN (VALUES (0,9.5,'A+'),(1,8.5,'A'),(2,8.0,'B+'),(3,7.0,'B'),(4,6.5,'C+'),
             (5,5.5,'C'),(6,5.0,'D+'),(7,4.0,'D'),(8,0.0,'F')) g(n,score,letter)
    ON g.n = (r.student_id + r.class_id) % 9
WHERE r.id >= 100;
SET IDENTITY_INSERT dbo.StudentEnrollments OFF;
GO

-- Extended demo cohort. A shared key links one department, course, section and
-- registration path. Keep the original demo IDs and registration scenarios intact.
DECLARE @sample TABLE (
    n INT PRIMARY KEY, subject VARCHAR(60), campus VARCHAR(30), module VARCHAR(60)
);
INSERT @sample (n, subject, campus, module)
SELECT (site.id - 1) * 20 + field.id, field.subject, site.campus, site.module
FROM (VALUES
    (1,'Robotics'), (2,'Aerospace Engineering'), (3,'Applied Statistics'),
    (4,'Computer Vision'), (5,'Industrial Design'), (6,'Renewable Energy'),
    (7,'Supply Chain Management'), (8,'Environmental Science'), (9,'Urban Planning'),
    (10,'Materials Science'), (11,'Digital Media'), (12,'Biomedical Engineering'),
    (13,'Architecture'), (14,'Marine Science'), (15,'Transportation Engineering'),
    (16,'Public Policy'), (17,'Economics'), (18,'Applied Linguistics'),
    (19,'Food Science'), (20,'Mechanical Engineering')
) field(id, subject)
CROSS JOIN (VALUES
    (1,'North','Introduction to'), (2,'South','Foundations of'), (3,'East','Methods in'),
    (4,'West','Research Topics in'), (5,'Central','Case Studies in'),
    (6,'Lakeview','Current Issues in'), (7,'Riverside','Advanced Topics in'),
    (8,'Hillcrest','Ethics in'), (9,'Brookfield','Project Management in'),
    (10,'Greenwood','Innovation in'), (11,'Oakridge','Modeling in'),
    (12,'Harbor','Applications of'), (13,'Meadow','Sustainability in'),
    (14,'Pinewood','Research Design in'), (15,'Summit','Capstone Seminar in')
) site(id, campus, module);

SET IDENTITY_INSERT dbo.Departments ON;
INSERT dbo.Departments (id, name, email)
SELECT 1000+n, CONCAT('Department of ',subject,' - ',campus,' Campus'), CONCAT('dept',n,'@example.org')
FROM @sample;
SET IDENTITY_INSERT dbo.Departments OFF;

-- Fifteen given names per language and ten family names per role.
SET IDENTITY_INSERT dbo.Users ON;
INSERT dbo.Users (id, email, password_hash, full_name, role)
SELECT r.base_id+s.n, CONCAT('demo',r.base_id+s.n,'@example.org'), u.password_hash,
       CASE WHEN s.n % 2 = 1 THEN CONCAT(
           CHOOSE(k.given_id,'Amelia','James','Grace','Henry','Eleanor','Thomas','Isla',
                  'Daniel','Clara','Lucas','Emily','Arthur','Alice','Noah','Sophie'), ' ',
           CHOOSE(k.family_id,'Parker','Morgan','Walker','Bennett','Turner','Campbell','Scott',
                  'Mitchell','Wilson','Reed','Ellis','Carter','Hayes','Collins','Murphy','Bell',
                  'Cooper','Foster','Taylor','Brooks','Hughes','Baker','Ward','Adams','Clarke',
                  'Evans','Watson','Hall','Lewis','Wood'))
       ELSE CONCAT(
           CHOOSE(k.family_id,N'Nguyễn',N'Trần',N'Lê',N'Phạm',N'Hoàng',N'Vũ',N'Đặng',N'Bùi',
                  N'Đỗ',N'Võ',N'Ngô',N'Dương',N'Đinh',N'Trịnh',N'Phan',N'Lý',N'Hồ',N'Mai',
                  N'Tạ',N'Cao',N'Lương',N'Tô',N'Quách',N'Đào',N'Huỳnh',N'Đoàn',N'Tống',
                  N'Lâm',N'Trương',N'Hà'), N' ',
           CHOOSE(k.given_id,N'Minh Khôi',N'Bảo Châu',N'Quang Hưng',N'Ngọc Ánh',N'Tuấn Anh',
                  N'Khánh Ngân',N'Đức Dũng',N'Thanh Thủy',N'Gia Bảo',N'Phương Thảo',N'Hữu Phúc',
                  N'Nhật Hạ',N'Anh Tuấn',N'Thùy Linh',N'Đình Phong')) END, r.role
FROM @sample s
CROSS JOIN (VALUES (1000,'Manager',0),(2000,'Lecturer',10),(3000,'Student',20)) r(base_id,role,first_family)
CROSS APPLY (VALUES ((s.n-1)/2 % 15 + 1, r.first_family + (s.n-1)/30 + 1)) k(given_id,family_id)
JOIN dbo.Users u ON u.id = 9;
SET IDENTITY_INSERT dbo.Users OFF;

INSERT dbo.Managers (id, manager_code)
SELECT 1000+n, CONCAT('MGR',RIGHT(CONCAT('000',n+3),4)) FROM @sample;
INSERT dbo.Lecturers (id, lecturer_code, department_id)
SELECT 2000+n, CONCAT('GV',4001+n), 1000+n FROM @sample;
INSERT dbo.Students (id, student_code, department_id, admission_year)
SELECT 3000+n, CONCAT('SV2023',RIGHT(CONCAT('0000',n),5)), 1000+n, 2023 FROM @sample;

-- All three semesters of 1930–2024. Reserve future years for Manager workflows.
INSERT dbo.Terms (academic_year, semester, is_current)
SELECT 1930+(n-1)/3, (n-1)%3+1, 0 FROM @sample WHERE n <= 285;

SET IDENTITY_INSERT dbo.Courses ON;
INSERT dbo.Courses (id, course_code, title, credits, department_id, status, progress_weight, final_weight)
SELECT 1000+n, CONCAT('AC',1000+n), CONCAT(module,' ',subject), 2+n%3, 1000+n, 'Active', 0.40, 0.60
FROM @sample;
SET IDENTITY_INSERT dbo.Courses OFF;

INSERT dbo.LecturersCourseParticipations (lecturer_id, course_id)
SELECT 2000+n, 1000+n FROM @sample;

-- Half the sections are open this term. The others have completed grades in 2025-2.
SET IDENTITY_INSERT dbo.CourseOfferings ON;
INSERT dbo.CourseOfferings (id, course_id, term_id, status)
SELECT 1000+n, 1000+n, IIF(n<=150,1,2), IIF(n<=150,'Open','Closed') FROM @sample;
SET IDENTITY_INSERT dbo.CourseOfferings OFF;

SET IDENTITY_INSERT dbo.CourseClasses ON;
INSERT dbo.CourseClasses (id, offering_id, class_code, lecturer_id, room, day_of_week, start_time, end_time, capacity, status)
SELECT o.id, o.id, CONCAT(c.course_code,'-01'), 2000+n, CONCAT('E',(n-1)/20+1,'-',101+(n-1)%20),
       (n-1)%6+1, IIF(n%2=0,'08:00','13:00'), IIF(n%2=0,'10:00','15:00'), 25+5*(n%8), o.status
FROM @sample s JOIN dbo.CourseOfferings o ON o.id=1000+s.n JOIN dbo.Courses c ON c.id=o.course_id;
SET IDENTITY_INSERT dbo.CourseClasses OFF;

SET IDENTITY_INSERT dbo.StudentCourseRequests ON;
INSERT dbo.StudentCourseRequests (id, student_id, offering_id, status, selected_at, locked_at)
SELECT 1000+n, 3000+n, 1000+n, 'Locked', DATEADD(minute,n,dates.start_at), DATEADD(day,1,dates.start_at)
FROM @sample
CROSS APPLY (VALUES (CONVERT(datetime2,IIF(n<=150,'20260801','20250201')))) dates(start_at);
SET IDENTITY_INSERT dbo.StudentCourseRequests OFF;

SET IDENTITY_INSERT dbo.StudentClassRequests ON;
INSERT dbo.StudentClassRequests (id, course_request_id, student_id, class_id, status, selected_at, locked_at)
SELECT r.id, r.id, r.student_id, r.offering_id, 'Locked', DATEADD(day,1,r.locked_at), DATEADD(day,2,r.locked_at)
FROM @sample s JOIN dbo.StudentCourseRequests r ON r.id=1000+s.n;
SET IDENTITY_INSERT dbo.StudentClassRequests OFF;

SET IDENTITY_INSERT dbo.StudentEnrollments ON;
INSERT dbo.StudentEnrollments (id, course_request_id, class_request_id, status, progress_score, final_score, letter_grade)
SELECT 1000+n, 1000+n, 1000+n, IIF(n<=150,'Verified','Completed'), g.score, g.score, g.letter
FROM @sample s
LEFT JOIN (VALUES (0,9.5,'A+'),(1,8.5,'A'),(2,8.0,'B+'),(3,7.0,'B'),(4,6.5,'C+'),
                  (5,5.5,'C'),(6,5.0,'D+'),(7,4.0,'D'),(8,0.0,'F')) g(idx,score,letter)
    ON s.n>150 AND g.idx=s.n%9;
SET IDENTITY_INSERT dbo.StudentEnrollments OFF;
GO
