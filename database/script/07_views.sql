-- Q03. Expiry disables writes, but does not archive the current term.
CREATE OR ALTER VIEW dbo.vw_CurrentCourseOfferings AS
SELECT o.id, o.course_id, o.term_id, c.department_id, t.academic_year, t.semester,
       c.course_code, c.title AS course_name, c.description, c.credits,
       d.name AS department_name, c.status AS course_status,
       t.academic_year * 10 + t.semester AS term, t.is_current, o.status,
       (SELECT COUNT(*) FROM dbo.CourseClasses cl WHERE cl.offering_id = o.id) AS class_count
FROM dbo.CourseOfferings o
JOIN dbo.Terms t ON t.id = o.term_id
JOIN dbo.Courses c ON c.id = o.course_id
JOIN dbo.Departments d ON d.id = c.department_id
WHERE t.is_current = 1 AND c.status = 'Active' AND o.status = 'Open';
GO
