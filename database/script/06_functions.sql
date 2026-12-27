-- Q05. The public projection omits account details and internal IDs.
CREATE OR ALTER FUNCTION dbo.fn_GetEligibleLecturers(@course_id INT)
RETURNS TABLE AS RETURN (
    SELECT l.id, l.lecturer_code, u.full_name, u.email, d.name AS department_name
    FROM dbo.LecturersCourseParticipations p
    JOIN dbo.Lecturers l ON l.id = p.lecturer_id
    JOIN dbo.Users u ON u.id = l.id
    LEFT JOIN dbo.Departments d ON d.id = l.department_id
    WHERE p.course_id = @course_id AND UPPER(u.status) = 'ACTIVE' AND UPPER(u.role) = 'LECTURER'
);
GO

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
