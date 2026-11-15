CREATE TABLE dbo.StudentEnrollments (
    id INT IDENTITY(1,1) NOT NULL,
    course_request_id INT NOT NULL,
    class_request_id INT NOT NULL,
    status VARCHAR(20) NOT NULL,
    progress_score DECIMAL(5,2) NULL,
    final_score DECIMAL(5,2) NULL,
    letter_grade VARCHAR(5) NULL
);
GO
