-- Q10/11: all statuses count. One row per class, including empty classes.
CREATE OR ALTER VIEW dbo.vw_ReportClassCapacity AS
SELECT o.term_id, cl.id AS class_id, cl.class_code, c.course_code, cl.capacity,
       COUNT(e.id) AS enrolled_count, cl.capacity - COUNT(e.id) AS remaining_seats
FROM dbo.CourseClasses cl
JOIN dbo.CourseOfferings o ON o.id = cl.offering_id
JOIN dbo.Courses c ON c.id = o.course_id
LEFT JOIN dbo.StudentClassRequests xr ON xr.class_id = cl.id
LEFT JOIN dbo.StudentEnrollments e ON e.class_request_id = xr.id
GROUP BY o.term_id, cl.id, cl.class_code, c.course_code, cl.capacity;
GO

-- Q16/17: keep historical rows regardless of the current catalog state.
CREATE OR ALTER VIEW dbo.vw_ReportEnrollments AS
SELECT e.id AS enrollment_id, s.id AS student_id, s.student_code, u.full_name, c.course_code,
       c.credits, cl.id AS class_id, cl.class_code, o.term_id, o.id AS offering_id,
       e.status, e.progress_score, e.final_score, e.letter_grade
FROM dbo.StudentEnrollments e
JOIN dbo.StudentClassRequests xr ON xr.id = e.class_request_id
JOIN dbo.StudentCourseRequests cr ON cr.id = xr.course_request_id
JOIN dbo.Students s ON s.id = cr.student_id
JOIN dbo.Users u ON u.id = s.id
JOIN dbo.CourseClasses cl ON cl.id = xr.class_id
JOIN dbo.CourseOfferings o ON o.id = cl.offering_id
JOIN dbo.Courses c ON c.id = o.course_id;
GO

-- Q12/20/24: aggregate each branch before joining. No denominator means NULL.
CREATE OR ALTER VIEW dbo.vw_ReportCourseDemand AS
WITH requests AS (
    SELECT offering_id, COUNT(*) AS total, COUNT(CASE WHEN status = 'Locked' THEN 1 END) AS locked
    FROM dbo.StudentCourseRequests GROUP BY offering_id
), enrollments AS (
    SELECT offering_id, COUNT(*) AS enrolled FROM dbo.vw_ReportEnrollments GROUP BY offering_id
)
SELECT o.term_id, o.id AS offering_id, c.course_code, c.title,
       COALESCE(r.total,0) AS total_course_requests, COALESCE(r.locked,0) AS locked_requests,
       COALESCE(e.enrolled,0) AS enrolled_count,
       CAST(100.0 * COALESCE(e.enrolled,0) / NULLIF(r.locked,0) AS DECIMAL(12,2)) AS conversion_percent,
       DENSE_RANK() OVER(PARTITION BY o.term_id ORDER BY COALESCE(r.locked,0) DESC) AS demand_rank,
       LAG(COALESCE(e.enrolled,0)) OVER(PARTITION BY c.id ORDER BY t.academic_year,t.semester) AS previous_enrolled
FROM dbo.CourseOfferings o
JOIN dbo.Terms t ON t.id = o.term_id
JOIN dbo.Courses c ON c.id = o.course_id
LEFT JOIN requests r ON r.offering_id = o.id
LEFT JOIN enrollments e ON e.offering_id = o.id;
GO

-- Q22: include lecturers without any assigned class in the selected term.
CREATE OR ALTER VIEW dbo.vw_ReportLecturerWorkload AS
SELECT t.id AS term_id, l.id AS lecturer_id, l.lecturer_code, u.full_name, COUNT(cl.id) AS class_count
FROM dbo.Lecturers l JOIN dbo.Users u ON u.id = l.id
CROSS JOIN dbo.Terms t
LEFT JOIN (dbo.CourseClasses cl JOIN dbo.CourseOfferings o ON o.id = cl.offering_id)
    ON cl.lecturer_id = l.id AND o.term_id = t.id
GROUP BY t.id,l.id,l.lecturer_code,u.full_name;
GO

-- Q18: descriptive statistics on all recorded final scores, including zero.
CREATE OR ALTER VIEW dbo.vw_ReportGradeStatistics AS
WITH scores AS (
    SELECT class_id, final_score,
           PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY final_score) OVER(PARTITION BY class_id) AS median
    FROM dbo.vw_ReportEnrollments WHERE final_score IS NOT NULL
), frequencies AS (
    SELECT class_id, final_score,
           DENSE_RANK() OVER(PARTITION BY class_id ORDER BY COUNT(*) DESC) AS freq_rank
    FROM scores GROUP BY class_id,final_score
), modes AS (
    SELECT class_id, STRING_AGG(CONVERT(VARCHAR(MAX),final_score), ',') WITHIN GROUP (ORDER BY final_score) AS modes
    FROM frequencies WHERE freq_rank = 1 GROUP BY class_id
), stats AS (
    SELECT class_id, COUNT(*) AS graded, AVG(final_score) AS average, MAX(median) AS median,
           VAR(final_score) AS variance, STDEV(final_score) AS stddev
    FROM scores GROUP BY class_id
)
SELECT c.term_id,c.class_id,c.class_code,c.course_code, COALESCE(s.graded,0) AS graded,
       c.enrolled_count - COALESCE(s.graded,0) AS ungraded, s.average,s.median,m.modes,s.variance,s.stddev
FROM dbo.vw_ReportClassCapacity c LEFT JOIN stats s ON s.class_id = c.class_id
LEFT JOIN modes m ON m.class_id = c.class_id;
GO

-- Q19: completed courses only. Keep ties for both ranks, use ID only for stable sequencing.
CREATE OR ALTER VIEW dbo.vw_ReportGradeRankings AS
WITH averages AS (
    SELECT term_id,student_id,student_code,full_name,
           CAST(SUM(final_score * credits) / NULLIF(SUM(credits),0) AS DECIMAL(9,4)) AS weighted_score
    FROM dbo.vw_ReportEnrollments WHERE status = 'Completed' AND final_score IS NOT NULL
    GROUP BY term_id,student_id,student_code,full_name HAVING SUM(credits) > 0
)
SELECT *, ROW_NUMBER() OVER(PARTITION BY term_id ORDER BY weighted_score DESC,student_id) AS row_number,
       RANK() OVER(PARTITION BY term_id ORDER BY weighted_score DESC) AS score_rank,
       DENSE_RANK() OVER(PARTITION BY term_id ORDER BY weighted_score DESC) AS dense_rank
FROM averages;
GO

-- Q25: SELECT * FROM dbo.vw_IntegrityIssues must return zero rows on a valid seed.
CREATE OR ALTER VIEW dbo.vw_IntegrityIssues AS
SELECT 'CLASS_REQUEST_MISMATCH' AS issue, x.id AS record_id
FROM dbo.StudentClassRequests x
JOIN dbo.StudentCourseRequests r ON r.id=x.course_request_id
JOIN dbo.CourseClasses c ON c.id=x.class_id
WHERE x.student_id<>r.student_id OR c.offering_id<>r.offering_id OR r.status<>'Locked'
UNION ALL
SELECT 'DUPLICATE_CLASS_REQUEST',course_request_id FROM dbo.StudentClassRequests
GROUP BY course_request_id HAVING COUNT(*)>1
UNION ALL
SELECT 'DUPLICATE_ENROLLMENT',class_request_id FROM dbo.StudentEnrollments
GROUP BY class_request_id HAVING COUNT(*)>1
UNION ALL
SELECT 'ENROLLMENT_MISMATCH',e.id FROM dbo.StudentEnrollments e
JOIN dbo.StudentClassRequests x ON x.id=e.class_request_id
WHERE x.status<>'Locked' OR e.course_request_id<>x.course_request_id
UNION ALL
SELECT 'MISSING_ENROLLMENT',x.id FROM dbo.StudentClassRequests x
WHERE x.status='Locked' AND NOT EXISTS (SELECT 1 FROM dbo.StudentEnrollments e WHERE e.class_request_id=x.id)
UNION ALL
SELECT 'MISSING_PARTICIPATION',cl.id FROM dbo.CourseClasses cl
JOIN dbo.CourseOfferings o ON o.id=cl.offering_id
WHERE NOT EXISTS (SELECT 1 FROM dbo.LecturersCourseParticipations p
                  WHERE p.course_id=o.course_id AND p.lecturer_id=cl.lecturer_id)
UNION ALL
SELECT 'OVER_CAPACITY',class_id FROM dbo.vw_ReportClassCapacity WHERE remaining_seats<0;
GO
