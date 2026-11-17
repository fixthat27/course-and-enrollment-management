CREATE TABLE dbo.Users (
    id INT IDENTITY(1,1) PRIMARY KEY,

    email NVARCHAR(255) NOT NULL UNIQUE,
    password_hash NVARCHAR(255) NOT NULL,
    
    full_name NVARCHAR(150) NOT NULL,
    dob DATE NULL,
    sex NVARCHAR(20) NULL,
    role NVARCHAR(20) NOT NULL,
    
    status NVARCHAR(20) NOT NULL
        CONSTRAINT DF_Users_Status DEFAULT N'Undergraduated',

    CONSTRAINT CK_Users_Role
        CHECK (role IN (N'Student', N'Lecturer', N'Manager'))
);

-- Student Enrollments Table 
CREATE TABLE dbo.StudentEnrollments (
    id INT IDENTITY(1,1) NOT NULL,
    course_request_id INT NOT NULL,
    class_request_id INT NOT NULL,
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_Enrollment_Status DEFAULT ('Verified'),
    progress_score DECIMAL(5,2) NULL,
    final_score DECIMAL(5,2) NULL,
    letter_grade VARCHAR(5) NULL,

    CONSTRAINT PK_StudentEnrollments
        PRIMARY KEY CLUSTERED (id),
    -- CONSTRAINT UQ_Enrollment_CourseRequest
    --     UNIQUE NONCLUSTERED (course_request_id), 
    -- CONSTRAINT UQ_Enrollment_ClassRequest
    --     UNIQUE NONCLUSTERED (class_request_id),
    -- CONSTRAINT FK_Enrollment_CourseRequest
    --     FOREIGN KEY (course_request_id)
    --     REFERENCES dbo.StudentCourseRequests(id),
    -- CONSTRAINT FK_Enrollment_ClassRequest
    --     FOREIGN KEY (class_request_id)
    --     REFERENCES dbo.StudentClassRequests(id)
);