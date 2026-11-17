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
