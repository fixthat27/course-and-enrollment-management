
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
