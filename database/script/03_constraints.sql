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