--------------------------------------------------
---------- 1. Department Management --------------
--------------------------------------------------
/*
    Departments
*/
CREATE TABLE dbo.Departments (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    name NVARCHAR(150) NOT NULL UNIQUE,
    email VARCHAR(255) NULL
);
GO

--------------------------------------------------
---------- 2. User & Identity Management ---------
--------------------------------------------------
/*
    Users,
    Managers,
    Lecturers,
    Students
*/
CREATE TABLE dbo.Users (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name NVARCHAR(150) NOT NULL,
    dob DATE NULL,
    gender VARCHAR(20) NULL,
    role VARCHAR(20) NOT NULL,
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_Users_Status DEFAULT 'Active'
);
GO

CREATE TABLE dbo.Managers (
    id INT NOT NULL
        CONSTRAINT PK_Managers PRIMARY KEY
        CONSTRAINT FK_Managers_Users FOREIGN KEY REFERENCES dbo.Users(id) ON DELETE CASCADE,

    manager_code VARCHAR(20) NOT NULL UNIQUE
);
GO

CREATE TABLE dbo.Lecturers (
    id INT NOT NULL
        CONSTRAINT PK_Lecturers PRIMARY KEY
        CONSTRAINT FK_Lecturers_Users FOREIGN KEY REFERENCES dbo.Users(id) ON DELETE CASCADE,

    lecturer_code VARCHAR(20) NOT NULL UNIQUE,
    personal_email NVARCHAR(254) NULL,
    department_id INT NULL
        CONSTRAINT FK_Lecturers_Departments FOREIGN KEY REFERENCES dbo.Departments(id) ON DELETE SET NULL
);
GO

CREATE TABLE dbo.Students (
    id INT NOT NULL
        CONSTRAINT PK_Students PRIMARY KEY
        CONSTRAINT FK_Students_Users FOREIGN KEY REFERENCES dbo.Users(id) ON DELETE CASCADE,

    student_code VARCHAR(20) NOT NULL UNIQUE,
    personal_email NVARCHAR(254) NULL,
    department_id INT NULL
        CONSTRAINT FK_Students_Departments FOREIGN KEY REFERENCES dbo.Departments(id) ON DELETE SET NULL,
    admission_year INT NULL,
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_Students_Status DEFAULT 'Undergraduate'
);
GO

--------------------------------------------------
---------- 3. Academic Management Tables ---------
--------------------------------------------------
/*  
    Terms,
    Courses, 
    CourseOfferings, 
    CourseClasses, 
    LecturersCourseParticipations
*/
CREATE TABLE dbo.Terms (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    academic_year INT NOT NULL,
    semester INT NOT NULL,
    is_current BIT NOT NULL CONSTRAINT DF_Terms_Current DEFAULT 0,
    course_reg_start DATETIME2 NULL,
    course_reg_end DATETIME2 NULL,
    class_reg_start DATETIME2 NULL,
    class_reg_end DATETIME2 NULL,

    CONSTRAINT UQ_Terms_AcademicYear_Semester
        UNIQUE (academic_year, semester)
);
GO

CREATE TABLE dbo.Courses (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    course_code VARCHAR(10) NOT NULL UNIQUE,
    title NVARCHAR(255) NOT NULL,
    description NVARCHAR(MAX) NULL,
    credits INT NOT NULL,
    progress_weight DECIMAL(3,2) NOT NULL,
    final_weight DECIMAL(3,2) NOT NULL,
    department_id INT NOT NULL
        CONSTRAINT FK_Courses_Departments FOREIGN KEY REFERENCES dbo.Departments(id),
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_Courses_Status DEFAULT 'Active'
);
GO

CREATE TABLE dbo.CourseOfferings (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    course_id INT NOT NULL
        CONSTRAINT FK_CourseOfferings_Courses FOREIGN KEY REFERENCES dbo.Courses(id),
    term_id INT NOT NULL
        CONSTRAINT FK_CourseOfferings_Terms FOREIGN KEY REFERENCES dbo.Terms(id),
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_CourseOfferings_Status DEFAULT 'Open',

    CONSTRAINT UQ_CourseOfferings_Course_Term
        UNIQUE (course_id, term_id)
);
GO

CREATE TABLE dbo.CourseClasses (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    offering_id INT NOT NULL
        CONSTRAINT FK_CourseClasses_CourseOfferings FOREIGN KEY REFERENCES dbo.CourseOfferings(id),
    class_code VARCHAR(20) NOT NULL UNIQUE,
    lecturer_id INT NOT NULL
        CONSTRAINT FK_CourseClasses_Lecturers FOREIGN KEY REFERENCES dbo.Lecturers(id),
    room VARCHAR(50) NOT NULL,
    day_of_week INT NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    capacity INT NOT NULL,
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_CourseClasses_Status DEFAULT 'Open'
);
GO

CREATE TABLE dbo.LecturersCourseParticipations (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    lecturer_id INT NOT NULL
        CONSTRAINT FK_LecturersCourseParticipations_Lecturers FOREIGN KEY REFERENCES dbo.Lecturers(id),
    course_id INT NOT NULL
        CONSTRAINT FK_LecturersCourseParticipations_Courses FOREIGN KEY REFERENCES dbo.Courses(id),

    CONSTRAINT UQ_LecturersCourseParticipations_Lecturer_Course
        UNIQUE (lecturer_id, course_id)
);
GO

--------------------------------------------------
---------- 4. Request Management Tables ----------
--------------------------------------------------
/*
    StudentCourseRequests,
    StudentClassRequests
*/
CREATE TABLE dbo.StudentCourseRequests (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    student_id INT NOT NULL
        CONSTRAINT FK_StudentCourseRequests_Students FOREIGN KEY REFERENCES dbo.Students(id),
    offering_id INT NOT NULL
        CONSTRAINT FK_StudentCourseRequests_CourseOfferings FOREIGN KEY REFERENCES dbo.CourseOfferings(id),
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_StudentCourseRequests_Status DEFAULT 'Selected',
    selected_at DATETIME2 NOT NULL,
    locked_at DATETIME2 NULL,

    CONSTRAINT UQ_StudentCourseRequests_Student_Offering
        UNIQUE (student_id, offering_id)
);
GO

CREATE TABLE dbo.StudentClassRequests (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    course_request_id INT NOT NULL
        CONSTRAINT FK_StudentClassRequests_CourseRequests FOREIGN KEY REFERENCES dbo.StudentCourseRequests(id),
    student_id INT NOT NULL
        CONSTRAINT FK_StudentClassRequests_Students FOREIGN KEY REFERENCES dbo.Students(id),
    class_id INT NOT NULL
        CONSTRAINT FK_StudentClassRequests_CourseClasses FOREIGN KEY REFERENCES dbo.CourseClasses(id),
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_StudentClassRequests_Status DEFAULT 'Selected',
    selected_at DATETIME2 NOT NULL,
    locked_at DATETIME2 NULL,

    CONSTRAINT UQ_StudentClassRequests_Student_Class
        UNIQUE (student_id, class_id)
);
GO

--------------------------------------------------
---------- 5. Student Enrollments & Grades -------
--------------------------------------------------
/*
    StudentEnrollments
*/
CREATE TABLE dbo.StudentEnrollments (
    id INT IDENTITY(1, 1) PRIMARY KEY,

    course_request_id INT NOT NULL
        CONSTRAINT FK_StudentEnrollments_CourseRequests FOREIGN KEY REFERENCES dbo.StudentCourseRequests(id),
    class_request_id INT NOT NULL
        CONSTRAINT FK_StudentEnrollments_ClassRequests FOREIGN KEY REFERENCES dbo.StudentClassRequests(id),
    status VARCHAR(20) NOT NULL
        CONSTRAINT DF_StudentEnrollments_Status DEFAULT 'Verified',
    progress_score DECIMAL(5, 2) NULL,
    final_score DECIMAL(5, 2) NULL,
    letter_grade VARCHAR(5) NULL,

    CONSTRAINT UQ_StudentEnrollments_Requests
        UNIQUE (course_request_id, class_request_id)
);
GO
