-- Read-only checks for the synthetic database. Run before and after the class switch.
IF DB_NAME() <> N'CourseEnrollmentManagement'
    THROW 50000, 'Select the isolated demo database first.', 1;

SELECT class_code, enrolled_count, remaining_seats
FROM dbo.vw_ReportClassCapacity
WHERE class_code IN ('IT3011-01','IT3011-02')
ORDER BY class_code;

SELECT cl.class_code, x.status AS request_status, x.locked_at, e.status AS enrollment_status
FROM dbo.StudentClassRequests AS x
JOIN dbo.Students AS s ON s.id = x.student_id
JOIN dbo.Users AS u ON u.id = s.id
JOIN dbo.CourseClasses AS cl ON cl.id = x.class_id
LEFT JOIN dbo.StudentEnrollments AS e ON e.class_request_id = x.id
WHERE u.email = 'demo18@example.org' AND cl.class_code IN ('IT3011-01','IT3011-02');

SELECT dbo.fn_ScoreToLetterGrade(dbo.fn_CalcWeightedScore(
    8.50, 9.00, progress_weight, final_weight)) AS example_grade
FROM dbo.Courses WHERE course_code = 'IT3011';
