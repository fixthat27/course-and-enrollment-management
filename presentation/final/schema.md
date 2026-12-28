# Relational schema

SQL Server 2022, main `e9a55fc4271550a65b48236a8ce475fe2a7edf4d`. The deployed catalog after scripts 01–10 contains 13 base tables and 19 foreign keys. All objects below use dbo. The fresh schema already includes the windows and weights from migration 001. Its temporary mapping table is not part of the application.

[Chen ERD](../../design/ERD.png) · [Relational diagram](../../design/Relational%20database.png) · [Physical keys and columns](erd.svg)

The Chen diagram shows the intended business relationships. The SQL catalog below describes the physical constraints. For example, lecturer participation uses a junction table, and unique pairs alone cannot enforce every one-to-one business rule.

Every table has a single id primary key. Each profile uses the corresponding Users.id as its primary key. The database allows zero or one row in each profile table per user. The account service must create exactly one profile matching the role. A nullable department permits an unaffiliated student or lecturer. A course requires a department.

The two composite request keys prevent duplicate pairs. They do not enforce one class choice per course request or one enrollment per class request. The application checks those limits under locks and verifies that the student, parent requests and offering agree. A confirmed seat uses StudentClassRequests.locked_at. All enrollment states count toward capacity.

## Table definitions

Each unique key below applies to the full tuple. Index lists show search keys only. For included columns see [04_indexes.sql](../../database/script/04_indexes.sql). CHECK predicates come from sys.check_constraints.

### Departments

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, IDENTITY(1,1) |  |
| `name` | nvarchar(150) | No | UK |  |
| `email` | varchar(255) | Yes |  |  |

- UNIQUE (name)
- UNIQUE (email) WHERE `([email] IS NOT NULL)`
- CHECK `(len(ltrim(rtrim([name])))>(0))`
- CHECK `([email] IS NULL OR [email] like '_%@_%._%' AND NOT [email] like '% %')`

### Users

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, IDENTITY(1,1) |  |
| `email` | varchar(255) | No | UK |  |
| `password_hash` | varchar(255) | No |  |  |
| `full_name` | nvarchar(150) | No |  |  |
| `dob` | date | Yes |  |  |
| `gender` | varchar(20) | Yes |  |  |
| `role` | varchar(20) | No |  |  |
| `status` | varchar(20) | No | DEFAULT ('Active') |  |

- Index `IX_Users_FullName` (full_name)
- Index `IX_Users_Role_Status` (role, status)
- UNIQUE (email)
- CHECK `([email] like '_%@_%._%' AND NOT [email] like '% %')`
- CHECK `(len(ltrim(rtrim([full_name])))>(0))`
- CHECK `(len(ltrim(rtrim([password_hash])))>(0))`
- CHECK `([gender] IS NULL OR ([gender]='OTHER' OR [gender]='FEMALE' OR [gender]='MALE' OR [gender]='Other' OR [gender]='Female' OR [gender]='Male'))`
- CHECK `([role]='STUDENT' OR [role]='LECTURER' OR [role]='MANAGER' OR [role]='Student' OR [role]='Lecturer' OR [role]='Manager')`
- CHECK `([status]='SUSPENDED' OR [status]='LOCKED' OR [status]='INACTIVE' OR [status]='ACTIVE' OR [status]='Suspended' OR [status]='Locked' OR [status]='Inactive' OR [status]='Active')`
- CHECK `([dob] IS NULL OR [dob]>='1930-01-01' AND [dob]<=dateadd(year,(-16),CONVERT([date],getdate())))`

### Managers

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, FK | Users.id · CASCADE |
| `manager_code` | varchar(20) | No | UK |  |

- UNIQUE (manager_code)
- CHECK `(len(ltrim(rtrim([manager_code])))>(0))`

### Lecturers

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, FK | Users.id · CASCADE |
| `lecturer_code` | varchar(20) | No | UK |  |
| `department_id` | int | Yes | FK | Departments.id · SET NULL |

- Index `IX_Lecturers_DepartmentId` (department_id)
- UNIQUE (lecturer_code)
- CHECK `(len(ltrim(rtrim([lecturer_code])))>(0))`

### Students

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, FK | Users.id · CASCADE |
| `student_code` | varchar(20) | No | UK |  |
| `department_id` | int | Yes | FK | Departments.id · SET NULL |
| `admission_year` | int | Yes |  |  |
| `status` | varchar(20) | No | DEFAULT ('Undergraduate') |  |

- Index `IX_Students_AdmissionYear` (admission_year)
- Index `IX_Students_DepartmentId` (department_id)
- UNIQUE (student_code)
- CHECK `(len(ltrim(rtrim([student_code])))>(0))`
- CHECK `([admission_year] IS NULL OR [admission_year]>=(1956) AND [admission_year]<=datepart(year,getdate()))`
- CHECK `([status]='Postgraduate' OR [status]='Graduate' OR [status]='Undergraduate')`

### Terms

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, IDENTITY(1,1) |  |
| `academic_year` | int | No |  |  |
| `semester` | int | No |  |  |
| `is_current` | bit | No | DEFAULT ((0)) |  |
| `course_reg_start` | datetime2(7) | Yes |  |  |
| `course_reg_end` | datetime2(7) | Yes |  |  |
| `class_reg_start` | datetime2(7) | Yes |  |  |
| `class_reg_end` | datetime2(7) | Yes |  |  |

- UNIQUE (academic_year, semester)
- UNIQUE (is_current) WHERE `([is_current]=(1))`
- CHECK `([academic_year]>(0))`
- CHECK `([semester]>=(1) AND [semester]<=(3))`
- CHECK `([course_reg_start] IS NULL AND [course_reg_end] IS NULL OR [course_reg_start] IS NOT NULL AND [course_reg_end] IS NOT NULL AND [course_reg_end]>[course_reg_start])`
- CHECK `([class_reg_start] IS NULL AND [class_reg_end] IS NULL OR [class_reg_start] IS NOT NULL AND [class_reg_end] IS NOT NULL AND [class_reg_end]>[class_reg_start])`

### Courses

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, IDENTITY(1,1) |  |
| `course_code` | varchar(10) | No | UK |  |
| `title` | nvarchar(255) | No |  |  |
| `description` | nvarchar(max) | Yes |  |  |
| `credits` | int | No |  |  |
| `progress_weight` | decimal(3,2) | No |  |  |
| `final_weight` | decimal(3,2) | No |  |  |
| `department_id` | int | No | FK | Departments.id · NO ACTION |
| `status` | varchar(20) | No | DEFAULT ('Active') |  |

- Index `IX_Courses_DepartmentId` (department_id)
- UNIQUE (course_code)
- CHECK `([credits]>=(0) AND [credits]<=(5))`
- CHECK `([status]='Inactive' OR [status]='Active')`
- CHECK `([progress_weight]>=(0) AND [progress_weight]<=(1) AND ([final_weight]>=(0) AND [final_weight]<=(1)) AND ([progress_weight]+[final_weight])=(1.00))`

### CourseOfferings

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, IDENTITY(1,1) |  |
| `course_id` | int | No | FK | Courses.id · NO ACTION |
| `term_id` | int | No | FK | Terms.id · NO ACTION |
| `status` | varchar(20) | No | DEFAULT ('Open') |  |

- Index `IX_CourseOfferings_Course_Term` (course_id, term_id)
- Index `IX_Offerings_TermStatus` (term_id, status)
- UNIQUE (course_id, term_id)
- CHECK `([status]='Closed' OR [status]='Close' OR [status]='Ongoing' OR [status]='Open')`

### CourseClasses

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, IDENTITY(1,1) |  |
| `offering_id` | int | No | FK | CourseOfferings.id · NO ACTION |
| `class_code` | varchar(20) | No | UK |  |
| `lecturer_id` | int | No | FK | Lecturers.id · NO ACTION |
| `room` | varchar(50) | No |  |  |
| `day_of_week` | int | No |  |  |
| `start_time` | time(7) | No |  |  |
| `end_time` | time(7) | No |  |  |
| `capacity` | int | No |  |  |
| `status` | varchar(20) | No | DEFAULT ('Open') |  |

- Index `IX_Classes_Lecturer` (lecturer_id, offering_id)
- Index `IX_CourseClasses_OfferingId` (offering_id)
- UNIQUE (class_code)
- CHECK `([day_of_week]>=(1) AND [day_of_week]<=(7))`
- CHECK `([end_time]>[start_time])`
- CHECK `([capacity]>(0) AND [capacity]<=(800))`
- CHECK `([status]='Closed' OR [status]='Close' OR [status]='Ongoing' OR [status]='Open')`

### LecturersCourseParticipations

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, IDENTITY(1,1) |  |
| `lecturer_id` | int | No | FK | Lecturers.id · NO ACTION |
| `course_id` | int | No | FK | Courses.id · NO ACTION |

- Index `IX_LecturersCourseParticipations_CourseId` (course_id)
- UNIQUE (lecturer_id, course_id)

### StudentCourseRequests

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, IDENTITY(1,1) |  |
| `student_id` | int | No | FK | Students.id · NO ACTION |
| `offering_id` | int | No | FK | CourseOfferings.id · NO ACTION |
| `status` | varchar(20) | No | DEFAULT ('Selected') |  |
| `selected_at` | datetime2(7) | No |  |  |
| `locked_at` | datetime2(7) | Yes |  |  |

- Index `IX_CourseRequests_Offering` (offering_id, status)
- Index `IX_StudentCourseRequests_Student_Offering` (student_id, offering_id)
- UNIQUE (student_id, offering_id)
- CHECK `([status]='Locked' OR [status]='Selected')`
- CHECK `([status]='Selected' AND [locked_at] IS NULL OR [status]='Locked' AND [locked_at] IS NOT NULL AND [locked_at]>=[selected_at])`

### StudentClassRequests

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, IDENTITY(1,1) |  |
| `course_request_id` | int | No | FK | StudentCourseRequests.id · NO ACTION |
| `student_id` | int | No | FK | Students.id · NO ACTION |
| `class_id` | int | No | FK | CourseClasses.id · NO ACTION |
| `status` | varchar(20) | No | DEFAULT ('Selected') |  |
| `selected_at` | datetime2(7) | No |  |  |
| `locked_at` | datetime2(7) | Yes |  |  |

- Index `IX_ClassRequests_Class` (class_id, status)
- Index `IX_ClassRequests_CourseRequest` (course_request_id)
- Index `IX_StudentClassRequests_Student_Class` (student_id, class_id)
- UNIQUE (student_id, class_id)
- CHECK `([status]='Locked' OR [status]='Selected')`
- CHECK `([status]='Selected' AND [locked_at] IS NULL OR [status]='Locked' AND [locked_at] IS NOT NULL AND [locked_at]>=[selected_at])`

### StudentEnrollments

| Column | SQL type | Nullable | Keys and default | References and delete action |
|---|---|---|---|---|
| `id` | int | No | PK, IDENTITY(1,1) |  |
| `course_request_id` | int | No | FK | StudentCourseRequests.id · NO ACTION |
| `class_request_id` | int | No | FK | StudentClassRequests.id · NO ACTION |
| `status` | varchar(20) | No | DEFAULT ('Verified') |  |
| `progress_score` | decimal(5,2) | Yes |  |  |
| `final_score` | decimal(5,2) | Yes |  |  |
| `letter_grade` | varchar(5) | Yes |  |  |

- Index `IX_Enrollments_ClassRequest` (class_request_id)
- Index `IX_StudentEnrollments_Status` (status)
- UNIQUE (course_request_id, class_request_id)
- CHECK `([status]='Dropped' OR [status]='Completed' OR [status]='Studying' OR [status]='Verified')`
- CHECK `([progress_score] IS NULL OR [progress_score]>=(0) AND [progress_score]<=(10))`
- CHECK `([final_score] IS NULL OR [final_score]>=(0) AND [final_score]<=(10))`
- CHECK `([letter_grade] IS NULL OR ([letter_grade]='F' OR [letter_grade]='D' OR [letter_grade]='D+' OR [letter_grade]='C' OR [letter_grade]='C+' OR [letter_grade]='B' OR [letter_grade]='B+' OR [letter_grade]='A' OR [letter_grade]='A+'))`
- CHECK `([status]<>'Completed' OR [progress_score] IS NOT NULL AND [final_score] IS NOT NULL AND [letter_grade] IS NOT NULL)`

## Derived objects and write paths

- Six functions support lecturer eligibility and teaching assignments, term credit totals, weighted scores, letter grades and Vietnamese name search.
- Eleven views cover current offerings, transcripts, public lecturers, occupancy, six Manager reports and integrity issues. In vw_ReportClassCapacity, LEFT JOIN preserves empty classes and COUNT(e.id) counts only matched enrollments.
- sp_SetCurrentTerm selects the active term. FastAPI calls sp_LockCourseRequestsByTerm for each student. The class deadline path uses the Python transaction service. sp_LockClassRequest is also available as a separate SQL routine.
- Four triggers guard course weights, offering relations and class changes and calculate letter grades. Missing scores yield NULL. The grading trigger applies fn_ScoreToLetterGrade to the unrounded weighted sum. Save scores before completion.
- The filtered current-term index permits zero or one current term. UTC windows include the start and exclude the end. The service serializes credit checks on Students and seat checks on CourseClasses. The 25-credit limit and timetable conflicts require checks across rows.
- cem_directory_reader grants access to the public directory view and normalization function. Membership is a deployment decision. API permissions and ownership checks remain separate.
