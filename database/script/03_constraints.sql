ALTER TABLE dbo.StudentEnrollments
ADD CONSTRAINT PK_StudentEnrollments
    PRIMARY KEY CLUSTERED (id);
GO

ALTER TABLE dbo.StudentEnrollments
ADD CONSTRAINT UQ_Enrollment_CourseRequest
    UNIQUE NONCLUSTERED (course_request_id);
GO

ALTER TABLE dbo.StudentEnrollments
ADD CONSTRAINT UQ_Enrollment_ClassRequest
    UNIQUE NONCLUSTERED (class_request_id);
GO

ALTER TABLE dbo.StudentEnrollments
ADD CONSTRAINT FK_Enrollment_CourseRequest
    FOREIGN KEY (course_request_id)
    REFERENCES dbo.StudentCourseRequests(id);
GO

ALTER TABLE dbo.StudentEnrollments
ADD CONSTRAINT FK_Enrollment_ClassRequest
    FOREIGN KEY (class_request_id)
    REFERENCES dbo.StudentClassRequests(id);
GO

ALTER TABLE dbo.StudentEnrollments
ADD CONSTRAINT DF_Enrollment_Status
    DEFAULT ('Verified') FOR status;
GO

ALTER TABLE dbo.StudentEnrollments
ADD CONSTRAINT CK_Enrollment_Status
    CHECK (status IN ('Verified', 'Studying', 'Completed', 'Dropped'));
GO

ALTER TABLE dbo.StudentEnrollments
ADD CONSTRAINT CK_Enrollment_ProgressScore
    CHECK (progress_score BETWEEN 0 AND 10);
GO

ALTER TABLE dbo.StudentEnrollments
ADD CONSTRAINT CK_Enrollment_FinalScore
    CHECK (final_score BETWEEN 0 AND 10);
GO

ALTER TABLE dbo.StudentEnrollments
ADD CONSTRAINT CK_Enrollment_LetterGrade
    CHECK (letter_grade IN ('A+', 'A', 'B+', 'B', 'C+', 'C', 'D+', 'D', 'F'));
GO

ALTER TABLE dbo.StudentEnrollments
ADD CONSTRAINT CK_Enrollment_Completed
    CHECK (
        status <> 'Completed'
        OR (
            progress_score IS NOT NULL
            AND final_score IS NOT NULL
            AND letter_grade IS NOT NULL
        )
    );
GO