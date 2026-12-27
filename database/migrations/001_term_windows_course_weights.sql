-- Upgrade the old 13-table database only. Back up first. Run as one batch.
-- Supply a reviewed mapping for EVERY course and explicitly choose a term
-- (or set @close_all = 1). No existing grades or request states are rewritten.
SET QUOTED_IDENTIFIER ON;
SET XACT_ABORT ON;
SET NOCOUNT ON;
DECLARE @current_term_id INT = NULL, @close_all BIT = 0;
CREATE TABLE #CourseWeights (
    course_code VARCHAR(10) COLLATE DATABASE_DEFAULT PRIMARY KEY,
    progress_weight DECIMAL(18,8) NOT NULL,
    final_weight DECIMAL(18,8) NOT NULL,
    CHECK (progress_weight = ROUND(progress_weight,2) AND final_weight = ROUND(final_weight,2)
           AND progress_weight BETWEEN 0 AND 1 AND final_weight BETWEEN 0 AND 1
           AND progress_weight + final_weight = 1.00)
);
-- INSERT #CourseWeights (course_code, progress_weight, final_weight) VALUES (...);
BEGIN TRY
    BEGIN TRANSACTION;
    IF COL_LENGTH('dbo.Terms','is_current') IS NOT NULL
        OR COL_LENGTH('dbo.Courses','progress_weight') IS NOT NULL
        THROW 51000, 'Already upgraded or partially upgraded. Inspect schema.', 1;
    IF (@close_all = 1 AND @current_term_id IS NOT NULL) OR
       (@close_all = 0 AND NOT EXISTS (SELECT 1 FROM dbo.Terms WITH (UPDLOCK,HOLDLOCK) WHERE id = @current_term_id))
        THROW 51001, 'Choose a valid term or explicitly close all.', 1;
    IF EXISTS (SELECT 1 FROM dbo.Courses c WITH (UPDLOCK,HOLDLOCK)
               FULL JOIN #CourseWeights w ON w.course_code = c.course_code
               WHERE c.id IS NULL OR w.course_code IS NULL)
        THROW 51002, 'Weight mapping must match every existing course exactly.', 1;

    ALTER TABLE dbo.Terms ADD
        is_current BIT NOT NULL CONSTRAINT DF_Terms_Current DEFAULT 0,
        course_reg_start DATETIME2 NULL,
        course_reg_end DATETIME2 NULL,
        class_reg_start DATETIME2 NULL,
        class_reg_end DATETIME2 NULL;
    ALTER TABLE dbo.Courses ADD progress_weight DECIMAL(3,2) NULL, final_weight DECIMAL(3,2) NULL;
    -- Compile references to new columns only after the ALTER statements.
    EXEC sys.sp_executesql N'
        UPDATE c SET progress_weight = w.progress_weight, final_weight = w.final_weight
        FROM dbo.Courses c JOIN #CourseWeights w ON w.course_code = c.course_code;
        UPDATE dbo.Terms SET is_current = 1 WHERE id = @term_id;
        ALTER TABLE dbo.Courses ALTER COLUMN progress_weight DECIMAL(3,2) NOT NULL;
        ALTER TABLE dbo.Courses ALTER COLUMN final_weight DECIMAL(3,2) NOT NULL;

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
    ', N'@term_id INT', @term_id = @current_term_id;
    COMMIT;
    DROP TABLE #CourseWeights;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    DROP TABLE IF EXISTS #CourseWeights;
    THROW;
END CATCH;
