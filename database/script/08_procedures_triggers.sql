-- Called in a transaction. A false flag clears only the named term.
CREATE OR ALTER PROCEDURE dbo.sp_SetCurrentTerm @term_id INT, @is_current BIT = 1
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    DECLARE @own BIT = CASE WHEN @@TRANCOUNT = 0 THEN 1 ELSE 0 END;
    IF @own = 1 BEGIN TRANSACTION;
    BEGIN TRY
        DECLARE @previous INT;
        SELECT @previous = id FROM dbo.Terms WITH (UPDLOCK, HOLDLOCK, INDEX(UX_Terms_Current))
        WHERE is_current = 1;
        IF @is_current IS NULL OR NOT EXISTS (SELECT 1 FROM dbo.Terms WITH (UPDLOCK,HOLDLOCK) WHERE id = @term_id)
            THROW 51100, 'Invalid term selection.', 1;
        IF @is_current = 1 AND @previous <> @term_id
            UPDATE dbo.Terms SET is_current = 0 WHERE id = @previous;
        UPDATE dbo.Terms SET is_current = @is_current WHERE id = @term_id AND is_current <> @is_current;
        IF @own = 1 COMMIT;
    END TRY
    BEGIN CATCH
        IF @own = 1 AND XACT_STATE() <> 0 ROLLBACK;
        THROW;
    END CATCH;
END;
GO

CREATE OR ALTER TRIGGER dbo.trg_Courses_ProtectWeights ON dbo.Courses AFTER UPDATE AS
BEGIN
    SET NOCOUNT ON;
    IF NOT (UPDATE(progress_weight) OR UPDATE(final_weight)) RETURN;
    IF EXISTS (
        SELECT 1 FROM inserted i JOIN deleted d ON d.id = i.id
        WHERE i.progress_weight <> d.progress_weight OR i.final_weight <> d.final_weight
    ) THROW 51101, 'Course weights are fixed at creation.', 1;
END;
GO

-- BR-16. Protect both relationships, including draft requests.
CREATE OR ALTER TRIGGER dbo.trg_Offerings_ProtectRelations ON dbo.CourseOfferings AFTER UPDATE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (
        SELECT 1 FROM inserted i JOIN deleted d ON i.id = d.id
        WHERE (i.course_id <> d.course_id OR i.term_id <> d.term_id)
          AND (EXISTS (SELECT 1 FROM dbo.CourseClasses WITH (HOLDLOCK) WHERE offering_id = i.id)
            OR EXISTS (SELECT 1 FROM dbo.StudentCourseRequests WITH (HOLDLOCK) WHERE offering_id = i.id))
    ) THROW 51102, 'Offering already in use.', 1;
END;
GO

CREATE OR ALTER TRIGGER dbo.trg_Classes_ProtectRegistration ON dbo.CourseClasses AFTER UPDATE AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (
        SELECT 1 FROM inserted i JOIN deleted d ON i.id = d.id
        CROSS APPLY (
            SELECT COUNT(xr.id) AS requests, COUNT(e.id) AS occupied
            FROM dbo.StudentClassRequests xr WITH (HOLDLOCK)
            LEFT JOIN dbo.StudentEnrollments e WITH (HOLDLOCK) ON e.class_request_id = xr.id
            WHERE xr.class_id = i.id
        ) s
        WHERE (s.requests > 0 AND i.offering_id <> d.offering_id)
           OR i.capacity < s.occupied
           OR (s.occupied > 0 AND (i.day_of_week <> d.day_of_week
                OR i.start_time <> d.start_time OR i.end_time <> d.end_time))
    ) THROW 51103, 'Class change would violate existing registrations.', 1;
END;
GO
