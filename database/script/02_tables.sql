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

CREATE TABLE dbo.StudentCourseRequests (
    id INT IDENTITY(1,1) NOT NULL,
    student_id INT NOT NULL,
    offering_id INT NOT NULL,
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_StudentCourseRequests_Status
        DEFAULT ('Selected'),
    selected_at DATETIME2 NULL,
    locked_at DATETIME2 NULL,

    CONSTRAINT PK_StudentCourseRequests
        PRIMARY KEY (id),

    CONSTRAINT FK_StudentCourseRequests_Students
        FOREIGN KEY (student_id)
        REFERENCES dbo.Students(id),

    CONSTRAINT FK_StudentCourseRequests_CourseOfferings
        FOREIGN KEY (offering_id)
        REFERENCES dbo.CourseOfferings(id)
);
GO

CREATE TABLE dbo.StudentClassRequests (
    id INT IDENTITY(1,1) NOT NULL,
    student_id INT NOT NULL,
    class_id INT NOT NULL,
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_StudentClassRequests_Status
        DEFAULT ('Selected'),
    selected_at DATETIME2 NULL,
    locked_at DATETIME2 NULL,

    CONSTRAINT PK_StudentClassRequests
        PRIMARY KEY (id),

    CONSTRAINT FK_StudentClassRequests_Students
        FOREIGN KEY (student_id)
        REFERENCES dbo.Students(id),

    CONSTRAINT FK_StudentClassRequests_CourseClasses
        FOREIGN KEY (class_id)
        REFERENCES dbo.CourseClasses(id)
);
GO
