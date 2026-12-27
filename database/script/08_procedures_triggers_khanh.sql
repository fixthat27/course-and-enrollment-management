CREATE OR ALTER TRIGGER dbo.trg_StudentEnrollments_CalcLetterGrade
ON dbo.StudentEnrollments AFTER INSERT, UPDATE AS
BEGIN
    SET NOCOUNT ON;
    IF TRIGGER_NESTLEVEL() > 1 RETURN;
    IF NOT (UPDATE(progress_score) OR UPDATE(final_score)) RETURN;

    UPDATE e SET letter_grade=dbo.fn_ScoreToLetterGrade(dbo.fn_CalcWeightedScore(
        i.progress_score, i.final_score, c.progress_weight, c.final_weight))
    FROM inserted i
    JOIN dbo.StudentEnrollments e ON e.id=i.id
    JOIN dbo.StudentClassRequests x ON x.id=i.class_request_id
    JOIN dbo.CourseClasses cl ON cl.id=x.class_id
    JOIN dbo.CourseOfferings o ON o.id=cl.offering_id
    JOIN dbo.Courses c ON c.id=o.course_id;
END;
GO

-- Internal confirmation primitive. The deadline coordinator owns timing and queue order.
CREATE OR ALTER PROCEDURE dbo.sp_LockClassRequest
    @student_id INT, @class_request_id INT, @enrollment_id INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @enrollment_id=NULL;
    DECLARE @own BIT=IIF(@@TRANCOUNT=0,1,0);
    IF @own=1 BEGIN TRANSACTION;
    ELSE SAVE TRANSACTION class_confirmation;
    BEGIN TRY
        DECLARE @request INT, @class INT, @term INT, @offering INT, @state VARCHAR(20),
                @active BIT, @capacity INT, @day INT, @start TIME, @end TIME;
        DECLARE @changed TABLE (id INT PRIMARY KEY);

        IF NOT EXISTS (SELECT 1 FROM dbo.Students WITH (XLOCK,HOLDLOCK) WHERE id=@student_id)
            THROW 51301, 'Student not found.', 1;
        IF NOT EXISTS (SELECT 1 FROM dbo.Users WITH (HOLDLOCK)
                       WHERE id=@student_id AND UPPER(role)='STUDENT' AND UPPER(status)='ACTIVE')
            THROW 51301, 'Invalid student account.', 1;

        SELECT @request=r.id, @class=x.class_id, @state=x.status, @offering=r.offering_id,
               @term=o.term_id, @active=IIF(c.status='Active' AND o.status='Open',1,0)
        FROM dbo.StudentClassRequests x WITH (UPDLOCK,HOLDLOCK)
        JOIN dbo.StudentCourseRequests r WITH (HOLDLOCK) ON r.id=x.course_request_id
        JOIN dbo.CourseOfferings o WITH (HOLDLOCK) ON o.id=r.offering_id
        JOIN dbo.Courses c WITH (HOLDLOCK) ON c.id=o.course_id
        WHERE x.id=@class_request_id AND x.student_id=@student_id
          AND r.student_id=@student_id AND r.status='Locked';
        IF @request IS NULL OR EXISTS (SELECT 1 FROM dbo.StudentClassRequests
                                      WHERE course_request_id=@request AND id<>@class_request_id)
            THROW 51302, 'Invalid class request.', 1;

        SELECT @capacity=capacity, @day=day_of_week, @start=start_time, @end=end_time,
               @active=IIF(@active=1 AND status='Open',1,0)
        FROM dbo.CourseClasses WITH (UPDLOCK,HOLDLOCK)
        WHERE id=@class AND offering_id=@offering;
        IF @capacity IS NULL THROW 51302, 'Inconsistent offering.', 1;

        SELECT @enrollment_id=id FROM dbo.StudentEnrollments
        WHERE course_request_id=@request AND class_request_id=@class_request_id;
        IF EXISTS (SELECT 1 FROM dbo.StudentEnrollments
                   WHERE (course_request_id=@request OR class_request_id=@class_request_id)
                     AND (@enrollment_id IS NULL OR id<>@enrollment_id))
           OR (@state='Locked' AND @enrollment_id IS NULL)
           OR (@state='Selected' AND @enrollment_id IS NOT NULL)
            THROW 51303, 'Inconsistent enrollment.', 1;

        IF @state='Selected'
        BEGIN
            IF @active=0 THROW 51304, 'Registration unavailable.', 1;
            IF EXISTS (SELECT 1 FROM dbo.vw_ClassOccupancy WHERE class_id=@class AND remaining_seats<=0)
                THROW 51305, 'Class full.', 1;
            IF EXISTS (
                SELECT 1 FROM dbo.StudentEnrollments e
                JOIN dbo.StudentClassRequests x ON x.id=e.class_request_id
                JOIN dbo.CourseClasses cl ON cl.id=x.class_id
                JOIN dbo.CourseOfferings o ON o.id=cl.offering_id
                WHERE x.student_id=@student_id AND e.status<>'Dropped' AND o.term_id=@term
                  AND cl.day_of_week=@day AND @start<cl.end_time AND cl.start_time<@end
            ) THROW 51306, 'Schedule conflict.', 1;

            UPDATE dbo.StudentClassRequests SET status='Locked', locked_at=SYSUTCDATETIME()
            WHERE id=@class_request_id AND status='Selected';
            IF @@ROWCOUNT<>1 THROW 51302, 'Class request changed.', 1;

            INSERT dbo.StudentEnrollments(course_request_id,class_request_id,status)
            OUTPUT INSERTED.id INTO @changed
            VALUES (@request,@class_request_id,'Verified');
            SELECT @enrollment_id=id FROM @changed;
        END;
        IF @own=1 COMMIT;
    END TRY
    BEGIN CATCH
        IF @own=1 AND XACT_STATE()<>0 ROLLBACK;
        ELSE IF @own=0 AND XACT_STATE()=1 ROLLBACK TRANSACTION class_confirmation;
        THROW;
    END CATCH;
END;
GO
