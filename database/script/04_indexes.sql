--------------------------------------------------
-- Indexes for Department Management
--------------------------------------------------
-- Filtered Unique Index cho Departments(email)
CREATE UNIQUE NONCLUSTERED INDEX UX_Departments_Email_NotNull 
ON dbo.Departments(email)
WHERE email IS NOT NULL;
GO

--------------------------------------------------
-- Indexes for User & Identity Management
--------------------------------------------------
-- Foreign Key index cho Students -> Departments & lọc SV theo khoa
CREATE NONCLUSTERED INDEX IX_Students_DepartmentId 
ON dbo.Students(department_id)
INCLUDE (student_code, admission_year);
GO

-- Index lọc sinh viên theo năm nhập học
CREATE NONCLUSTERED INDEX IX_Students_AdmissionYear 
ON dbo.Students(admission_year)
INCLUDE (student_code, department_id);
GO

-- Foreign Key index cho Lecturers -> Departments
CREATE NONCLUSTERED INDEX IX_Lecturers_DepartmentId 
ON dbo.Lecturers(department_id)
INCLUDE (lecturer_code);
GO

-- Composite Index cho Users theo role và status
CREATE NONCLUSTERED INDEX IX_Users_Role_Status 
ON dbo.Users(role, status)
INCLUDE (full_name, email);
GO

-- Index tìm kiếm theo họ tên người dùng
CREATE NONCLUSTERED INDEX IX_Users_FullName 
ON dbo.Users(full_name)
INCLUDE (email, role, status);
GO

--------------------------------------------------
-- Indexes for Academic Management Tables
--------------------------------------------------
CREATE NONCLUSTERED INDEX IX_Courses_DepartmentId 
ON dbo.Courses(department_id)
INCLUDE (course_code, title, credits);
GO

CREATE NONCLUSTERED INDEX IX_CourseOfferings_Course_Term 
ON dbo.CourseOfferings(course_id, term_id);
GO

CREATE NONCLUSTERED INDEX IX_CourseClasses_OfferingId 
ON dbo.CourseClasses(offering_id)
INCLUDE (class_code, lecturer_id, room, day_of_week);
GO

CREATE NONCLUSTERED INDEX IX_LecturersCourseParticipations_CourseId
ON dbo.LecturersCourseParticipations(course_id);
GO

--------------------------------------------------
-- Indexes for Requests & Enrollments
--------------------------------------------------
CREATE NONCLUSTERED INDEX IX_StudentCourseRequests_Student_Offering
ON dbo.StudentCourseRequests(student_id, offering_id);
GO

CREATE NONCLUSTERED INDEX IX_StudentClassRequests_Student_Class
ON dbo.StudentClassRequests(student_id, class_id);
GO

CREATE NONCLUSTERED INDEX IX_StudentEnrollments_Status
ON dbo.StudentEnrollments(status);
GO

-- Current term, registration joins and reporting paths
CREATE UNIQUE INDEX UX_Terms_Current ON dbo.Terms(is_current) WHERE is_current = 1;
CREATE INDEX IX_Offerings_TermStatus ON dbo.CourseOfferings(term_id, status) INCLUDE (course_id);
CREATE INDEX IX_Classes_Lecturer ON dbo.CourseClasses(lecturer_id, offering_id)
    INCLUDE (class_code, capacity, status, day_of_week, start_time, end_time, room);
CREATE INDEX IX_CourseRequests_Offering ON dbo.StudentCourseRequests(offering_id, status) INCLUDE (student_id);
CREATE INDEX IX_ClassRequests_CourseRequest ON dbo.StudentClassRequests(course_request_id)
    INCLUDE (student_id, class_id, status, locked_at);
CREATE INDEX IX_ClassRequests_Class ON dbo.StudentClassRequests(class_id, status)
    INCLUDE (course_request_id, student_id);
CREATE INDEX IX_Enrollments_ClassRequest ON dbo.StudentEnrollments(class_request_id)
    INCLUDE (course_request_id, status, progress_score, final_score, letter_grade);
GO
