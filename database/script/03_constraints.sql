-- Constraints for Academic Management Tables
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

-- Constraints for Course and Class Requests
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
