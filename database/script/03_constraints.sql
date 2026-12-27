--------------------------------------------------
-- Constraints for Department Management
--------------------------------------------------
ALTER TABLE dbo.Departments
    ADD CONSTRAINT CK_Departments_Name_NotEmpty 
        CHECK (LEN(LTRIM(RTRIM(name))) > 0),
    CONSTRAINT CK_Departments_Email_Format
        CHECK (email IS NULL OR (email LIKE '_%@_%._%' AND email NOT LIKE '% %'));
GO

--------------------------------------------------
-- Constraints for User & Identity Management
--------------------------------------------------
ALTER TABLE dbo.Users
    ADD CONSTRAINT CK_Users_Email_Format 
        CHECK (email LIKE '_%@_%._%' AND email NOT LIKE '% %'),
    CONSTRAINT CK_Users_FullName_NotEmpty
        CHECK (LEN(LTRIM(RTRIM(full_name))) > 0),
    CONSTRAINT CK_Users_PasswordHash_NotEmpty
        CHECK (LEN(LTRIM(RTRIM(password_hash))) > 0),
    CONSTRAINT CK_Users_Gender
        CHECK (gender IS NULL OR gender IN ('Male', 'Female', 'Other', 'MALE', 'FEMALE', 'OTHER')),
    CONSTRAINT CK_Users_Role
        CHECK (role IN ('Manager', 'Lecturer', 'Student', 'MANAGER', 'LECTURER', 'STUDENT')),
    CONSTRAINT CK_Users_Status
        CHECK (status IN ('Active', 'Inactive', 'Locked', 'Suspended', 'ACTIVE', 'INACTIVE', 'LOCKED', 'SUSPENDED')),
    CONSTRAINT CK_Users_DOB
        CHECK (dob IS NULL OR (dob >= '1930-01-01' AND dob <= DATEADD(YEAR, -16, CAST(GETDATE() AS DATE))));
GO

ALTER TABLE dbo.Managers
    ADD CONSTRAINT CK_Managers_Code_NotEmpty 
        CHECK (LEN(LTRIM(RTRIM(manager_code))) > 0);
GO

ALTER TABLE dbo.Lecturers
    ADD CONSTRAINT CK_Lecturers_Code_NotEmpty 
        CHECK (LEN(LTRIM(RTRIM(lecturer_code))) > 0);
GO

ALTER TABLE dbo.Students
    ADD CONSTRAINT CK_Students_Code_NotEmpty 
        CHECK (LEN(LTRIM(RTRIM(student_code))) > 0),
    CONSTRAINT CK_Students_AdmissionYear
        CHECK (admission_year IS NULL OR (admission_year >= 1956 AND admission_year <= YEAR(GETDATE()))),
    CONSTRAINT CK_Students_Status
        CHECK (status IN ('Undergraduate', 'Graduate', 'Postgraduate'));
GO

--------------------------------------------------
-- Constraints for Academic Management Tables
--------------------------------------------------
ALTER TABLE dbo.Terms 
    ADD CONSTRAINT CK_Terms_AcademicYear
        CHECK (academic_year > 0),
    CONSTRAINT CK_Terms_Semester
        CHECK (semester BETWEEN 1 AND 3);
GO

ALTER TABLE dbo.Courses
    ADD CONSTRAINT CK_Courses_Credits
        CHECK (credits >= 0 AND credits <= 5),
    CONSTRAINT CK_Courses_Status
        CHECK (status IN ('Active', 'Inactive'));
GO

ALTER TABLE dbo.Terms WITH CHECK ADD
    CONSTRAINT CK_Terms_CourseWindow CHECK (
        (course_reg_start IS NULL AND course_reg_end IS NULL) OR
        (course_reg_start IS NOT NULL AND course_reg_end IS NOT NULL AND course_reg_end > course_reg_start)
    ),
    CONSTRAINT CK_Terms_ClassWindow CHECK (
        (class_reg_start IS NULL AND class_reg_end IS NULL) OR
        (class_reg_start IS NOT NULL AND class_reg_end IS NOT NULL AND class_reg_end > class_reg_start)
    );

ALTER TABLE dbo.Courses WITH CHECK ADD CONSTRAINT CK_Courses_Weights CHECK (
    progress_weight BETWEEN 0 AND 1 AND final_weight BETWEEN 0 AND 1
    AND progress_weight + final_weight = 1.00
);
GO

ALTER TABLE dbo.CourseOfferings
    ADD CONSTRAINT CK_CourseOfferings_Status
        CHECK (status IN ('Open', 'Ongoing', 'Close', 'Closed'));
GO

ALTER TABLE dbo.CourseClasses
    ADD CONSTRAINT CK_CourseClasses_DayOfWeek
        CHECK (day_of_week BETWEEN 1 AND 7),
    CONSTRAINT CK_CourseClasses_Time
        CHECK (end_time > start_time),
    CONSTRAINT CK_CourseClasses_Capacity
        CHECK (capacity > 0 AND capacity <= 800),
    CONSTRAINT CK_CourseClasses_Status
        CHECK (status IN ('Open', 'Ongoing', 'Close', 'Closed'));
GO

--------------------------------------------------
-- Constraints for Course and Class Requests
--------------------------------------------------
-- Selected is a draft without a lock time; Locked always records when it was locked.
-- Removing a draft deletes the row, so there is no Cancelled state.
ALTER TABLE dbo.StudentCourseRequests
    ADD CONSTRAINT CK_StudentCourseRequests_Status
        CHECK (status IN ('Selected', 'Locked')),
    CONSTRAINT CK_StudentCourseRequests_LockTime
        CHECK (
            (status = 'Selected' AND locked_at IS NULL)
            OR (
                status = 'Locked'
                AND locked_at IS NOT NULL
                AND locked_at >= selected_at
            )
        );
GO

ALTER TABLE dbo.StudentClassRequests
    ADD CONSTRAINT CK_StudentClassRequests_Status
        CHECK (status IN ('Selected', 'Locked')),
    CONSTRAINT CK_StudentClassRequests_LockTime
        CHECK (
            (status = 'Selected' AND locked_at IS NULL)
            OR (
                status = 'Locked'
                AND locked_at IS NOT NULL
                AND locked_at >= selected_at
            )
        );
GO

--------------------------------------------------
-- Constraints for Student Enrollments
--------------------------------------------------
ALTER TABLE dbo.StudentEnrollments
    ADD CONSTRAINT CK_StudentEnrollments_Status
        CHECK (status IN ('Verified', 'Studying', 'Completed', 'Dropped')),
    CONSTRAINT CK_StudentEnrollments_ProgressScore
        CHECK (progress_score IS NULL OR (progress_score BETWEEN 0 AND 10)),
    CONSTRAINT CK_StudentEnrollments_FinalScore
        CHECK (final_score IS NULL OR (final_score BETWEEN 0 AND 10)),
    CONSTRAINT CK_StudentEnrollments_LetterGrade
        CHECK (letter_grade IS NULL OR letter_grade IN ('A+', 'A', 'B+', 'B', 'C+', 'C', 'D+', 'D', 'F')),
    CONSTRAINT CK_StudentEnrollments_Completed
        CHECK (
            status <> 'Completed'
            OR (
                progress_score IS NOT NULL
                AND final_score IS NOT NULL
                AND letter_grade IS NOT NULL
            )
        );
GO
