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