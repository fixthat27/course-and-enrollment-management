-- BR-11. Selected and Locked both count, and the DDL allows no other request status.
-- Callers that decide on the result must already hold the Students row lock.
CREATE OR ALTER FUNCTION dbo.fn_StudentTermCredits(@student_id INT, @term_id INT)
RETURNS INT AS
BEGIN
    RETURN (
        SELECT COALESCE(SUM(c.credits), 0)
        FROM dbo.StudentCourseRequests cr
        JOIN dbo.CourseOfferings o ON o.id = cr.offering_id
        JOIN dbo.Courses c ON c.id = o.course_id
        WHERE cr.student_id = @student_id AND o.term_id = @term_id
    );
END;
GO
