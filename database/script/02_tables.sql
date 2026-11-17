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