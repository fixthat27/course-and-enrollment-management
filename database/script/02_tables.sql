CREATE TABLE Departments (
    id INT IDENTITY(1,1) NOT NULL,
    name NVARCHAR(150) NOT NULL,
    email VARCHAR(255) NULL,
    
    CONSTRAINT PK_Departments PRIMARY KEY (id)
);

CREATE TABLE Users (
    id INT IDENTITY(1,1) NOT NULL,
    email VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name NVARCHAR(150) NOT NULL,
    dob DATE NULL,
    gender VARCHAR(20) NULL,
    role VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL,
    
    CONSTRAINT PK_Users PRIMARY KEY (id)
);

CREATE TABLE Managers (
    user_id INT NOT NULL,
    manager_code VARCHAR(20) NOT NULL,
    
    CONSTRAINT PK_Managers PRIMARY KEY (user_id),
    CONSTRAINT FK_Managers_Users FOREIGN KEY (user_id) 
        REFERENCES Users(id) ON DELETE CASCADE
);

CREATE TABLE Students (
    user_id INT NOT NULL,
    student_code VARCHAR(20) NOT NULL,
    department_id INT NULL,
    admission_year INT NULL,
    
    CONSTRAINT PK_Students PRIMARY KEY (user_id),
    CONSTRAINT FK_Students_Users FOREIGN KEY (user_id) 
        REFERENCES Users(id) ON DELETE CASCADE,
    CONSTRAINT FK_Students_Departments FOREIGN KEY (department_id) 
        REFERENCES Departments(id) ON DELETE SET NULL
);
--------------------------------------------------
---------- Student Enrollments Table ----------
--------------------------------------------------
CREATE TABLE dbo.StudentEnrollments (
    id INT IDENTITY(1,1) NOT NULL
        CONSTRAINT PK_StudentEnrollments PRIMARY KEY CLUSTERED,

CREATE TABLE Lecturers (
    user_id INT NOT NULL,
    lecturer_code VARCHAR(20) NOT NULL,
    department_id INT NULL,
    
    CONSTRAINT PK_Lecturers PRIMARY KEY (user_id),
    CONSTRAINT FK_Lecturers_Users FOREIGN KEY (user_id) 
        REFERENCES Users(id) ON DELETE CASCADE,
    CONSTRAINT FK_Lecturers_Departments FOREIGN KEY (department_id) 
        REFERENCES Departments(id) ON DELETE SET NULL
);
GO
    course_request_id INT NOT NULL
        -- CONSTRAINT UQ_Enrollment_CourseRequest UNIQUE NONCLUSTERED
        -- CONSTRAINT FK_Enrollment_CourseRequest
        --     REFERENCES dbo.StudentCourseRequests(id),

    class_request_id INT NOT NULL
        -- CONSTRAINT UQ_Enrollment_ClassRequest UNIQUE NONCLUSTERED
        -- CONSTRAINT FK_Enrollment_ClassRequest
        --     REFERENCES dbo.StudentClassRequests(id),

    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_Enrollment_Status DEFAULT ('Verified'),

    progress_score DECIMAL(5,2) NULL,
    final_score DECIMAL(5,2) NULL,
    letter_grade VARCHAR(5) NULL
);
--------------------------------------------------
---------- Academic Management Tables ----------
--------------------------------------------------
/*  
    Courses, 
    Terms, 
    CourseOfferings, 
    CourseClasses, 
    LecturersCourseAssignemnts
*/
CREATE TABLE dbo.Courses (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    course_code VARCHAR(10) NOT NULL UNIQUE,
    title NVARCHAR(255) NOT NULL,
    description NVARCHAR(MAX) NULL,
    credits INT NOT NULL,
    department_id INT NOT NULL,
        -- CONSTRAINT FK_Courses_Departments FOREIGN KEY REFERENCES dbo.Departments(id),
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_Courses_Status DEFAULT N'Active',
)

CREATE TABLE dbo.CourseOfferings (
    id INT IDENTITY(1, 1) PRIMARY KEY,
        -- CONSTRAINT FK_CourseOfferings_StudentCourseRequests FOREIGN KEY REFERENCES dbo.StudentCourseRequests(offering_id),

    course_id INT NOT NULL 
        CONSTRAINT FK_CourseOfferings_Courses FOREIGN KEY REFERENCES dbo.Courses(id),
    term_id INT NOT NULL,
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_CourseOfferings_Status DEFAULT N'Open',

)

CREATE TABLE dbo.CourseClasses (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    offering_id INT NOT NULL
        CONSTRAINT FK_CourseClasses_CourseOfferings FOREIGN KEY REFERENCES dbo.CourseOfferings(id),
    class_code VARCHAR(20) NOT NULL UNIQUE,
    -- TODO: Uncomment foreign key constraint to Users table when merging.
    lecturer_id INT NOT NULL
        -- CONSTRAINT FK_CourseClasses_Users FOREIGN KEY REFERENCES dbo.Users(id),
    room VARCHAR(50) NOT NULL,
    day_of_week INT NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    capacity INT NOT NULL,
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_CourseClasses_Status DEFAULT N'Open',
)

CREATE TABLE dbo.Terms (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    academic_year INT NOT NULL,
    semester INT NOT NULL,
)

CREATE TABLE dbo.LecturersCourseAssignments (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    -- TODO: Uncomment foreign key constraint to Users table when merging.
    lecturer_id INT NOT NULL
        -- CONSTRAINT FK_LecturersCourseAssignments_Users FOREIGN KEY REFERENCES dbo.Users(id),
    class_id INT NOT NULL
        CONSTRAINT FK_LecturersCourseAssignments_CourseClasses FOREIGN KEY REFERENCES dbo.CourseClasses(id),
)
--------------------------------------------------
---------- Request Management Tables ----------
--------------------------------------------------
/*
  StudentCourseRequests
  StudentClassRequests
*/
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
--------------------------------------------------
