-- ==========================================
-- PHẦN 1: RÀNG BUỘC UNIQUE 
-- ==========================================
ALTER TABLE Departments
ADD CONSTRAINT UQ_Departments_Name UNIQUE (name);

ALTER TABLE Users
ADD CONSTRAINT UQ_Users_Email UNIQUE (email);

ALTER TABLE Managers
ADD CONSTRAINT UQ_Managers_ManagerCode UNIQUE (manager_code);

ALTER TABLE Students
ADD CONSTRAINT UQ_Students_StudentCode UNIQUE (student_code);

ALTER TABLE Lecturers
ADD CONSTRAINT UQ_Lecturers_LecturerCode UNIQUE (lecturer_code);

-- ==========================================
-- PHẦN 2: RÀNG BUỘC DEFAULT
-- ==========================================
ALTER TABLE Users
ADD CONSTRAINT DF_Users_Status DEFAULT 'ACTIVE' FOR status;

-- ==========================================
-- PHẦN 3: RÀNG BUỘC CHECK CHO BẢNG DEPARTMENTS
-- ==========================================
ALTER TABLE Departments
ADD CONSTRAINT CK_Departments_Name_NotEmpty 
CHECK (LEN(LTRIM(RTRIM(name))) > 0);

ALTER TABLE Departments
ADD CONSTRAINT CK_Departments_Email_Format 
CHECK (email IS NULL OR (email LIKE '_%@_%._%' AND email NOT LIKE '% %'));

-- ==========================================
-- PHẦN 4: RÀNG BUỘC CHECK CHO BẢNG USERS
-- ==========================================
ALTER TABLE Users
ADD CONSTRAINT CK_Users_Email_Format 
CHECK (email LIKE '_%@_%._%' AND email NOT LIKE '% %');

ALTER TABLE Users
ADD CONSTRAINT CK_Users_FullName_NotEmpty 
CHECK (LEN(LTRIM(RTRIM(full_name))) > 0);

ALTER TABLE Users
ADD CONSTRAINT CK_Users_PasswordHash_NotEmpty 
CHECK (LEN(LTRIM(RTRIM(password_hash))) > 0);

ALTER TABLE Users
ADD CONSTRAINT CK_Users_Gender 
CHECK (gender IS NULL OR gender IN ('MALE', 'FEMALE', 'OTHER'));

ALTER TABLE Users
ADD CONSTRAINT CK_Users_Role 
CHECK (role IN ('MANAGER', 'LECTURER', 'STUDENT'));

ALTER TABLE Users
ADD CONSTRAINT CK_Users_Status 
CHECK (status IN ('ACTIVE', 'INACTIVE', 'LOCKED', 'SUSPENDED'));

ALTER TABLE Users
ADD CONSTRAINT CK_Users_DOB 
CHECK (dob IS NULL OR (dob >= '1930-01-01' AND dob <= DATEADD(YEAR, -16, CAST(GETDATE() AS DATE))));

-- ==========================================
-- PHẦN 5: RÀNG BUỘC CHECK CHO MANAGERS, STUDENTS, LECTURERS
-- ==========================================
ALTER TABLE Managers
ADD CONSTRAINT CK_Managers_Code_NotEmpty 
CHECK (LEN(LTRIM(RTRIM(manager_code))) > 0);

ALTER TABLE Students
ADD CONSTRAINT CK_Students_Code_NotEmpty 
CHECK (LEN(LTRIM(RTRIM(student_code))) > 0);

ALTER TABLE Lecturers
ADD CONSTRAINT CK_Lecturers_Code_NotEmpty 
CHECK (LEN(LTRIM(RTRIM(lecturer_code))) > 0);

ALTER TABLE Students
ADD CONSTRAINT CK_Students_AdmissionYear 
CHECK (admission_year IS NULL OR (admission_year >= 1956 AND admission_year <= YEAR(GETDATE())));
--------------------------------------------------
-- Constraints for Student Enrollments Table
--------------------------------------------------
ALTER TABLE dbo.StudentEnrollments
    ADD CONSTRAINT CK_Enrollment_Status
        CHECK (status IN ('Verified', 'Studying', 'Completed', 'Dropped')),

    ADD CONSTRAINT CK_Enrollment_ProgressScore
        CHECK (progress_score BETWEEN 0 AND 10),

    ADD CONSTRAINT CK_Enrollment_FinalScore
        CHECK (final_score BETWEEN 0 AND 10),

    ADD CONSTRAINT CK_Enrollment_LetterGrade
        CHECK (letter_grade IN ('A+', 'A', 'B+', 'B', 'C+', 'C', 'D+', 'D', 'F')),
    ADD CONSTRAINT CK_Enrollment_Completed
        CHECK (
            status <> 'Completed'
            OR (
                progress_score IS NOT NULL
                AND final_score IS NOT NULL
                AND letter_grade IS NOT NULL
            )
        );
--------------------------------------------------
-- Constraints for Academic Management Tables
--------------------------------------------------
ALTER TABLE dbo.Courses
    ADD CONSTRAINT CK_Courses_Credits
        CHECK (credits >= 0 AND credits <= 5),
    ADD CONSTRAINT CK_Courses_Status
        CHECK (status IN (N'Active', N'Inactive'));
    
ALTER TABLE dbo.CourseOfferings
    ADD CONSTRAINT CK_CourseOfferings_Status
        CHECK (status IN (N'Open', N'Ongoing', N'Close'));

ALTER TABLE dbo.CourseClasses
    ADD CONSTRAINT CK_CourseClasses_DayOfWeek
        CHECK (day_of_week BETWEEN 1 AND 7),
    ADD CONSTRAINT CK_CourseClasses_Capacity
        CHECK (capacity > 0 AND capacity <= 800),
    ADD CONSTRAINT CK_CourseClasses_Status
        CHECK (status IN (N'Open', N'Ongoing', N'Close'));

ALTER TABLE dbo.Terms 
    ADD CONSTRAINT CK_Terms_AcademicYear
        CHECK (academic_year > 0),
    ADD CONSTRAINT CK_Terms_Semester
        CHECK (semester BETWEEN 1 AND 3);

-- NO CONSTRAINTS FOR dbo.LecturersCourseAssignemnts
--------------------------------------------------
-- Constraints for Course and Class Requests
--------------------------------------------------
ALTER TABLE dbo.StudentCourseRequests
ADD CONSTRAINT CK_StudentCourseRequests_LockTime
CHECK (
    locked_at IS NULL
    OR (
        selected_at IS NOT NULL
        AND locked_at >= selected_at
    )
);
GO

ALTER TABLE dbo.StudentClassRequests
ADD CONSTRAINT CK_StudentClassRequests_LockTime
CHECK (
    locked_at IS NULL
    OR (
        selected_at IS NOT NULL
        AND locked_at >= selected_at
    )
);
GO
