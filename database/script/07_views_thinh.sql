CREATE OR ALTER VIEW dbo.vw_PublicLecturers AS
SELECT l.id, l.lecturer_code, u.full_name, u.email, d.name AS department_name,
       (SELECT c.course_code, c.title
        FROM dbo.LecturersCourseParticipations p
        JOIN dbo.Courses c ON c.id = p.course_id
        WHERE p.lecturer_id = l.id
        ORDER BY c.course_code, c.id FOR JSON PATH) AS courses
FROM dbo.Lecturers l
JOIN dbo.Users u ON u.id = l.id
LEFT JOIN dbo.Departments d ON d.id = l.department_id
WHERE u.role = 'Lecturer' AND u.status = 'Active';
GO
