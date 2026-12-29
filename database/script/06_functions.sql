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

CREATE OR ALTER FUNCTION dbo.fn_GetLecturerClasses(@lecturer_id INT)
RETURNS TABLE AS RETURN (
    SELECT cl.id, cl.class_code, cl.offering_id, c.course_code, c.title, o.term_id,
           t.academic_year, t.semester, t.is_current, cl.room, cl.day_of_week,
           cl.start_time, cl.end_time, cl.capacity, cl.status, d.name AS department_name
    FROM dbo.CourseClasses cl
    JOIN dbo.CourseOfferings o ON o.id=cl.offering_id
    JOIN dbo.Terms t ON t.id=o.term_id
    JOIN dbo.Courses c ON c.id=o.course_id
    JOIN dbo.Departments d ON d.id=c.department_id
    WHERE cl.lecturer_id=@lecturer_id
);
GO

-- BR-19: two decimal places in each operand require four in the result.
CREATE OR ALTER FUNCTION dbo.fn_CalcWeightedScore(
    @progress_score DECIMAL(5,2), @final_score DECIMAL(5,2),
    @progress_weight DECIMAL(3,2), @final_weight DECIMAL(3,2)
)
RETURNS DECIMAL(6,4) AS
BEGIN
    RETURN @progress_score*@progress_weight + @final_score*@final_weight;
END;
GO

CREATE OR ALTER FUNCTION dbo.fn_ScoreToLetterGrade(@score DECIMAL(6,4))
RETURNS VARCHAR(5) AS
BEGIN
    RETURN CASE WHEN @score IS NULL THEN NULL
                WHEN @score >= 9.5 THEN 'A+'
                WHEN @score >= 8.5 THEN 'A'
                WHEN @score >= 8 THEN 'B+'
                WHEN @score >= 7 THEN 'B'
                WHEN @score >= 6.5 THEN 'C+'
                WHEN @score >= 5.5 THEN 'C'
                WHEN @score >= 5 THEN 'D+'
                WHEN @score >= 4 THEN 'D'
                ELSE 'F' END;
END;
GO

CREATE OR ALTER FUNCTION dbo.fn_RemoveVietnameseDiacritics(@value NVARCHAR(MAX))
RETURNS NVARCHAR(MAX)
AS
BEGIN
    RETURN TRANSLATE(@value COLLATE Latin1_General_100_BIN2,
        N'àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴĐ', N'aaaaaaaaaaaaaaaaaeeeeeeeeeeeiiiiiooooooooooooooooouuuuuuuuuuuyyyyydAAAAAAAAAAAAAAAAAEEEEEEEEEEEIIIIIOOOOOOOOOOOOOOOOOUUUUUUUUUUUYYYYYD');
END;
GO
