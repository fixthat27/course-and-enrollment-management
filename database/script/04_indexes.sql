-- 03. Additional indexes for StudentEnrollments
-- Run after constraints.sql.
-- PK_StudentEnrollments already creates a unique clustered index on id.
-- UQ_Enrollment_CourseRequest and UQ_Enrollment_ClassRequest
-- already create unique nonclustered indexes on their columns.
-- Do NOT duplicate them with CREATE INDEX.

-- Optional: enable only when real queries frequently filter by status
-- and query plans show an improvement.
-- CREATE NONCLUSTERED INDEX IX_Enrollment_Status
--     ON dbo.StudentEnrollments(status);
-- GO

-- No additional index is required for the baseline design.
