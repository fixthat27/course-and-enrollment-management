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
