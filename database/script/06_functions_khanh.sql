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
