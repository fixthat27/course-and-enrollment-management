-- Read-only acceptance checks immediately after 02-10, before demo writes.
SET NOCOUNT ON;
IF (SELECT COUNT(*) FROM dbo.Terms WHERE is_current=1) <> 1
    THROW 51100, 'Expected one current term.', 1;
IF EXISTS (SELECT 1 FROM dbo.vw_IntegrityIssues)
    THROW 51101, 'Inspect dbo.vw_IntegrityIssues.', 1;

IF EXISTS (
    SELECT 1 FROM dbo.Users u
    LEFT JOIN dbo.Students s ON s.id=u.id
    LEFT JOIN dbo.Lecturers l ON l.id=u.id
    LEFT JOIN dbo.Managers m ON m.id=u.id
    WHERE IIF(s.id IS NULL,0,1) <> IIF(u.role='Student',1,0)
       OR IIF(l.id IS NULL,0,1) <> IIF(u.role='Lecturer',1,0)
       OR IIF(m.id IS NULL,0,1) <> IIF(u.role='Manager',1,0)
) THROW 51102, 'Profile mismatch.', 1;

IF EXISTS (
    SELECT 1 FROM dbo.vw_ReportClassCapacity
    WHERE capacity NOT BETWEEN 40 AND 150 OR enrolled_count NOT BETWEEN 40 AND capacity
       OR enrolled_count*100 < capacity*95
) THROW 51103, 'Invalid class size.', 1;

IF EXISTS (
    SELECT 1 FROM dbo.StudentCourseRequests r
    JOIN dbo.CourseOfferings o ON o.id=r.offering_id
    JOIN dbo.Courses c ON c.id=o.course_id
    JOIN dbo.Terms t ON t.id=o.term_id
    JOIN dbo.Students s ON s.id=r.student_id
    GROUP BY r.student_id,o.term_id
    HAVING SUM(c.credits)>25 OR MAX(s.admission_year)>MIN(t.academic_year)
) THROW 51104, 'Credit limit or admission year violation.', 1;

IF EXISTS (
    SELECT 1 FROM dbo.CourseClasses a
    JOIN dbo.CourseOfferings oa ON oa.id=a.offering_id
    JOIN dbo.CourseClasses b ON a.id<b.id AND a.day_of_week=b.day_of_week
        AND a.start_time<b.end_time AND b.start_time<a.end_time
    JOIN dbo.CourseOfferings ob ON ob.id=b.offering_id AND ob.term_id=oa.term_id
    WHERE a.lecturer_id=b.lecturer_id OR a.room=b.room
) THROW 51105, 'Lecturer or room conflict.', 1;

-- Include drafts, exclude dropped enrollments only for schedule checks.
IF EXISTS (
    SELECT 1 FROM (
        SELECT c.start_time, MAX(c.end_time) OVER (
            PARTITION BY x.student_id,o.term_id,c.day_of_week
            ORDER BY c.start_time,x.id ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
        ) AS prior_end
        FROM dbo.StudentClassRequests x
        JOIN dbo.CourseClasses c ON c.id=x.class_id
        JOIN dbo.CourseOfferings o ON o.id=c.offering_id
        LEFT JOIN dbo.StudentEnrollments e ON e.class_request_id=x.id
        WHERE e.id IS NULL OR e.status<>'Dropped'
    ) s WHERE s.start_time<s.prior_end
) THROW 51106, 'Student schedule conflict.', 1;


IF EXISTS (
    SELECT 1 FROM dbo.vw_ReportEnrollments e
    JOIN dbo.Courses c ON c.course_code=e.course_code
    WHERE ISNULL(e.letter_grade,'?') <> ISNULL(dbo.fn_ScoreToLetterGrade(
        dbo.fn_CalcWeightedScore(e.progress_score,e.final_score,c.progress_weight,c.final_weight)), '?')
) THROW 51107, 'Grade mismatch.', 1;

IF NOT EXISTS (
    SELECT 1 FROM dbo.vw_ReportClassCapacity v
    JOIN dbo.StudentClassRequests x ON x.class_id=v.class_id
    WHERE v.remaining_seats=1 AND x.status='Selected'
    GROUP BY v.class_id HAVING COUNT(*)>=2
) THROW 51108, 'Missing last-seat competition.', 1;

-- The synthetic names contain only letters and single spaces. Keep the last
-- word and append the initials of all preceding words, in their original order.
;WITH names AS (
    SELECT id, LOWER(dbo.fn_RemoveVietnameseDiacritics(full_name)) AS rest,
           CAST('' AS nvarchar(max)) AS initials
    FROM dbo.Users
    UNION ALL
    SELECT id, SUBSTRING(rest, CHARINDEX(' ',rest)+1,150), initials+LEFT(rest,1)
    FROM names WHERE CHARINDEX(' ',rest)>0
)
SELECT u.id INTO #bad_email
FROM names n
JOIN dbo.Users u ON u.id=n.id
LEFT JOIN dbo.Students s ON s.id=u.id
LEFT JOIN dbo.Lecturers l ON l.id=u.id
LEFT JOIN dbo.Departments d ON d.id=l.department_id
LEFT JOIN dbo.Managers m ON m.id=u.id
WHERE CHARINDEX(' ',n.rest)=0 AND u.email COLLATE Latin1_General_100_BIN2 <>
    CONCAT(n.rest,n.initials,CASE u.role
        WHEN 'Student' THEN '.student'+SUBSTRING(s.student_code,5,7)
        WHEN 'Lecturer' THEN '.lecturer.'+LEFT(d.email,CHARINDEX('@',d.email)-1)+'0'+RIGHT(l.lecturer_code,4)
        WHEN 'Manager' THEN '.manager0'+RIGHT(m.manager_code,4)
    END,'@example.com');
IF EXISTS (SELECT 1 FROM #bad_email) THROW 51109, 'Login email mismatch.', 1;
DROP TABLE #bad_email;

IF NOT EXISTS (
    SELECT 1 FROM dbo.StudentCourseRequests r
    JOIN dbo.CourseOfferings o ON o.id=r.offering_id
    JOIN dbo.Courses c ON c.id=o.course_id
    JOIN dbo.Terms t ON t.id=o.term_id AND t.is_current=1
    GROUP BY r.student_id HAVING SUM(c.credits)=25
) THROW 51110, 'Missing 25-credit boundary.', 1;

IF NOT EXISTS (
    SELECT 1 FROM dbo.vw_StudentTranscript a
    JOIN dbo.vw_StudentTranscript b ON a.student_id=b.student_id AND a.course_code=b.course_code
    WHERE a.is_current=0 AND b.is_current=0 AND a.letter_grade='F' AND b.letter_grade<>'F'
      AND a.academic_year*10+a.semester < b.academic_year*10+b.semester
) THROW 51111, 'Missing successful retake.', 1;

SELECT COUNT(*) AS classes, MIN(enrolled_count) AS smallest, MAX(enrolled_count) AS largest,
       MIN(100.0*enrolled_count/capacity) AS min_percent,
       SUM(IIF(remaining_seats=0,1,0)) AS full_classes,
       SUM(IIF(remaining_seats=1,1,0)) AS one_seat_left
FROM dbo.vw_ReportClassCapacity;
SELECT status, COUNT(*) AS enrollments FROM dbo.StudentEnrollments GROUP BY status;
SELECT t.name, SUM(p.rows) AS row_count FROM sys.tables t
JOIN sys.partitions p ON p.object_id=t.object_id AND p.index_id IN (0,1)
WHERE t.schema_id=SCHEMA_ID('dbo') GROUP BY t.name ORDER BY t.name;
GO
