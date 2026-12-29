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

-- BR-15: all official enrollments occupy a seat, including Dropped.
CREATE OR ALTER VIEW dbo.vw_ClassOccupancy AS
SELECT cl.id AS class_id, cl.capacity, ISNULL(n.occupied, 0) AS enrolled_count,
       cl.capacity - ISNULL(n.occupied, 0) AS remaining_seats
FROM dbo.CourseClasses cl
LEFT JOIN (
    SELECT x.class_id, COUNT(*) AS occupied
    FROM dbo.StudentClassRequests x JOIN dbo.StudentEnrollments e ON e.class_request_id=x.id
    GROUP BY x.class_id
) n ON n.class_id=cl.id;
GO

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
