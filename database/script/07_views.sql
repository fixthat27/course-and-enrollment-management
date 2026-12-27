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

-- Q17. One row per official enrollment in every term. Readers filter is_current = 0 for history.
-- Current course, offering and class states are not filtered, so closed records keep their history.
CREATE OR ALTER VIEW dbo.vw_StudentTranscript AS
SELECT cr.student_id, t.is_current, e.id AS enrollment_id, e.class_request_id, o.term_id,
       t.academic_year, t.semester, c.course_code, c.title, c.credits AS credit, cl.class_code,
       e.status, e.progress_score, e.final_score, e.letter_grade,
       xr.locked_at AS registered_at
FROM dbo.StudentEnrollments e
JOIN dbo.StudentClassRequests xr ON xr.id = e.class_request_id
JOIN dbo.StudentCourseRequests cr ON cr.id = xr.course_request_id
JOIN dbo.CourseClasses cl ON cl.id = xr.class_id
JOIN dbo.CourseOfferings o ON o.id = cl.offering_id
JOIN dbo.Courses c ON c.id = o.course_id
JOIN dbo.Terms t ON t.id = o.term_id;
GO
