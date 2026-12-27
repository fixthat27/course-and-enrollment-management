-- BR-10/11. Lock all Selected course requests of one student in one term, or none of them.
-- Returns the locked request IDs. An already locked term returns no rows and changes nothing.
-- The registration window is not checked because the deadline worker runs after it closes.
-- Errors: 51201 student, 51202 term, 51203 dependents on a draft, 51204 inactive course,
--         51205 closed offering, 51206 more than 25 credits.
CREATE OR ALTER PROCEDURE dbo.sp_LockCourseRequestsByTerm @student_id INT, @term_id INT
AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @own BIT = CASE WHEN @@TRANCOUNT = 0 THEN 1 ELSE 0 END;
    -- XACT_ABORT would doom a caller's transaction on a business error and break its savepoints.
    IF @own = 1 SET XACT_ABORT ON;
    IF @own = 1 BEGIN TRANSACTION;
    BEGIN TRY
        DECLARE @student INT;
        DECLARE @pending TABLE (id INT PRIMARY KEY, course_status VARCHAR(20), offering_status VARCHAR(20));
        DECLARE @locked TABLE (id INT PRIMARY KEY);

        -- The student row comes first, as in every registration write, so credits cannot change below.
        SELECT @student = id FROM dbo.Students WITH (UPDLOCK, HOLDLOCK) WHERE id = @student_id;
        IF @student IS NULL THROW 51201, 'Student was not found.', 1;
        IF NOT EXISTS (SELECT 1 FROM dbo.Terms WITH (HOLDLOCK) WHERE id = @term_id)
            THROW 51202, 'Term was not found.', 1;

        INSERT @pending (id, course_status, offering_status)
        SELECT cr.id, c.status, o.status
        FROM dbo.StudentCourseRequests cr WITH (UPDLOCK, HOLDLOCK)
        JOIN dbo.CourseOfferings o WITH (HOLDLOCK) ON o.id = cr.offering_id
        JOIN dbo.Courses c WITH (HOLDLOCK) ON c.id = o.course_id
        WHERE cr.student_id = @student_id AND o.term_id = @term_id AND cr.status = 'Selected';

        IF EXISTS (SELECT 1 FROM @pending)
        BEGIN
            IF EXISTS (SELECT 1 FROM @pending p JOIN dbo.StudentClassRequests xr ON xr.course_request_id = p.id)
               OR EXISTS (SELECT 1 FROM @pending p JOIN dbo.StudentEnrollments e ON e.course_request_id = p.id)
                THROW 51203, 'Selected course request has dependents.', 1;
            IF EXISTS (SELECT 1 FROM @pending WHERE course_status <> 'Active')
                THROW 51204, 'Course is inactive.', 1;
            IF EXISTS (SELECT 1 FROM @pending WHERE offering_status <> 'Open')
                THROW 51205, 'Offering is closed for registration.', 1;
            IF dbo.fn_StudentTermCredits(@student_id, @term_id) > 25
                THROW 51206, 'Term credit limit exceeded.', 1;

            UPDATE cr SET status = 'Locked', locked_at = SYSUTCDATETIME()
            OUTPUT INSERTED.id INTO @locked
            FROM dbo.StudentCourseRequests cr JOIN @pending p ON p.id = cr.id;
        END;
        IF @own = 1 COMMIT;
        SELECT id FROM @locked ORDER BY id;
    END TRY
    BEGIN CATCH
        IF @own = 1 AND XACT_STATE() <> 0 ROLLBACK;
        THROW;
    END CATCH;
END;
GO
