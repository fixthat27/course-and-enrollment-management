USE CourseEnrollmentManagement;

-- List course
SELECT 
	co.id, 
	c.course_code,
	c.title,
	t.academic_year * 10 + t.semester AS term, 
	co.status 
	FROM CourseOfferings co
		JOIN Courses c ON co.course_id = c.id
		JOIN Terms t ON co.term_id = t.id
	ORDER BY co.id
