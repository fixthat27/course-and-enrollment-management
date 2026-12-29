# Course and Enrollment Management — Specification 1.2

## 1. Scope and sources

The portal separates demand for a course, a student's choice of class and a confirmed seat. A course can run in several terms. Each offering can have several classes. A student chooses an offering first and a class later.

Use the [README](../README.md) for setup, demo accounts, import formats and test commands. The [relational diagram](../design/Relational%20database.png) shows the conceptual relationships. The checked-in SQL Server scripts determine physical names, nullability, keys and constraints. The [OpenAPI document](http://localhost:8000/openapi.json) describes the registered HTTP interface. Resolve disagreements with the team before changing behavior.

## 2. Requirements

### Functional requirements

FR-01 through FR-12 are required. FR-13 provides the demonstration interface.

| ID | Capability |
| --- | --- |
| FR-01 | Sign in with email and password and enforce Student, Lecturer and Manager access. |
| FR-02 | Manage accounts, role profiles and departments. |
| FR-03 | Search and maintain the course catalog. |
| FR-04 | Manage terms, registration windows, offerings, classes, capacity and schedules. |
| FR-05 | Maintain lecturer participation in courses. |
| FR-06 | Assign eligible lecturers to classes. |
| FR-07 | Select and remove course requests and confirm them at the deadline. |
| FR-08 | Choose, switch or remove a class before confirmation. |
| FR-09 | Confirm class requests and create enrollments atomically. |
| FR-10 | Show the student's timetable, academic history and results. |
| FR-11 | Show assigned rosters and allow lecturers to record and finalize grades. |
| FR-12 | Report on demand, conversion, occupancy, enrollment, workload and grades. |
| FR-13 | Demonstrate role-specific workflows through the web portal. |

### Business rules

| ID | Rule |
| --- | --- |
| BR-01 | Create the account and exactly one matching role profile in one transaction. Verify the active account and object access on the server. |
| BR-02 | Enforce unique login email, role-specific codes, course code and department name. A non-null department email must also be unique. |
| BR-03 | A course is a catalog entry. An offering is unique per course and term. Each class belongs to one offering and has a unique code. |
| BR-04 | Open new offerings for active courses. New student selections require an active course and open offering. |
| BR-05 | Each lecturer and course pair occurs at most once in participation. |
| BR-06 | Assign only active lecturers who participate in the course. Reject overlapping teaching assignments in the term. |
| BR-07 | Protect a participation used by a class. An enrolled class retains its lecturer. |
| BR-08 | Participation carries no term, approval history or status. |
| BR-09 | One course request per student and offering. Only its owner can remove a Selected request. |
| BR-10 | The server sets `selected_at`. Selected requires a null `locked_at`. Locked requires `locked_at >= selected_at`. Neither request type may be edited after locking. |
| BR-11 | A Manager sets at most one current term through `sp_SetCurrentTerm`. Enforce separate windows and a total of at most 25 Selected plus Locked credits per student and term. |
| BR-12 | A class request requires the student's own Locked course request for the same offering. Allow at most one class request per parent. |
| BR-13 | A Selected class can be switched or removed during its window. Switching resets priority. |
| BR-14 | Locking a class request and inserting one Verified enrollment form one transaction. Repeating confirmation returns the existing enrollment. |
| BR-15 | Count every enrollment, including Completed and Dropped, toward capacity. Selected requests reserve no seats. |
| BR-16 | Capacity cannot fall below occupancy. Freeze the weekday and times after enrollment, the class offering after requests and the offering course and term after classes or requests. |
| BR-17 | Selection and replacement check other drafts and non-Dropped enrollments in the same term and weekday. Confirmation checks non-Dropped enrollments in priority order, excluding drafts. Adjacent meetings are allowed. |
| BR-18 | Only the assigned lecturer writes scores. Each component is null or 0–10 with at most two decimal places. Null means ungraded. |
| BR-19 | Course weights are immutable. Derive the letter grade from both scores. Save scores before completion. Completed results cannot be reopened. |
| BR-20 | Use official enrollments for schedules, rosters, history and grade reports. Preserve history when catalog entries become inactive or close. |

## 3. Registration and grading

### Deadlines

Store registration instants in UTC. The portal uses Asia/Ho_Chi_Minh. A window is open when `start <= SYSUTCDATETIME() < end`. Two null boundaries close it without scheduling confirmation. A missing boundary or reversed interval is invalid. Class meeting times are local weekly times, with Monday numbered 1.

The [worker](../backend/app/modules/registration/confirmation/worker.py) checks the current term at startup and waits ten seconds between sweeps. It processes due course requests by student and term, then class requests by `selected_at` and `id`. A full class leaves the request Selected. Keep the term current until the sweep completes. The worker can process expired windows even though Student writes are closed. No public manual lock endpoint exists.

### Grades

Both weights are required in SQL, each between 0 and 1 with a sum of 1.00. The API supplies 0.50 and 0.50 when both are omitted. Supplying only one fails validation. Changing a weight requires deleting and recreating an unreferenced course.

The trigger uses `progress_score × progress_weight + final_score × final_weight` without rounding before comparison. A missing component leaves the letter grade null. Apply the first matching threshold from left to right.

| Minimum | 9.5 | 8.5 | 8 | 7 | 6.5 | 5.5 | 5 | 4 | Below 4 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Grade | A+ | A | B+ | B | C+ | C | D+ | D | F |

### Transaction boundaries

Serialize credit checks on the Student row. For seat allocation, lock the Student and then the target class with `UPDLOCK, HOLDLOCK` on the same connection. Recheck ownership, state, offering, eligibility, meeting times and occupancy before writing. Capacity changes must coordinate on the same class row. Time intervals overlap when `new.start_time < old.end_time AND old.start_time < new.end_time`. Roll back the entire operation on failure and bound deadlock retries. Test contention with independent SQL Server connections.

## 4. Database schema

[Tables](../database/script/02_tables.sql) · [Constraints](../database/script/03_constraints.sql) · [Indexes](../database/script/04_indexes.sql)

Profile primary keys reference `Users.id`. Follow `StudentEnrollments.class_request_id` to the class request, then follow its course request to the student and its class to the offering. Both branches must resolve to the same offering. Read the confirmation timestamp from `StudentClassRequests.locked_at`.

The two composite unique keys do not enforce one child per parent. Services must check BR-12 and BR-14 under lock and verify redundant keys. Treat mismatches as integrity failures. The filtered current-term index allows zero or one current term.

```dbml
Project CourseEnrollmentManagement {
  database_type: 'SQL Server'
}

Table Departments {
  id int [pk, increment]
  name nvarchar(150) [not null, unique]
  email varchar(255) [note: 'unique when non-null (filtered index)']
}

Table Users {
  id int [pk, increment]
  email varchar(255) [not null, unique]
  password_hash varchar(255) [not null]
  full_name nvarchar(150) [not null]
  dob date
  gender varchar(20)
  role varchar(20) [not null]
  status varchar(20) [not null, default: 'Active']
}

Table Managers {
  id int [pk, ref: - Users.id, note: 'ON DELETE CASCADE']
  manager_code varchar(20) [not null, unique]
}

Table Lecturers {
  id int [pk, ref: - Users.id, note: 'ON DELETE CASCADE']
  lecturer_code varchar(20) [not null, unique]
  department_id int [ref: > Departments.id, note: 'ON DELETE SET NULL']
}

Table Students {
  id int [pk, ref: - Users.id, note: 'ON DELETE CASCADE']
  student_code varchar(20) [not null, unique]
  department_id int [ref: > Departments.id, note: 'ON DELETE SET NULL']
  admission_year int
  status varchar(20) [not null, default: 'Undergraduate']
}

Table Terms {
  id int [pk, increment]
  academic_year int [not null]
  semester int [not null]
  is_current bit [not null, default: 0, note: 'unique when set']
  course_reg_start datetime2
  course_reg_end datetime2
  class_reg_start datetime2
  class_reg_end datetime2
  indexes { (academic_year, semester) [unique] }
}

Table Courses {
  id int [pk, increment]
  course_code varchar(10) [not null, unique]
  title nvarchar(255) [not null]
  description nvarchar(max)
  credits int [not null]
  progress_weight decimal(3,2) [not null]
  final_weight decimal(3,2) [not null]
  department_id int [not null, ref: > Departments.id]
  status varchar(20) [not null, default: 'Active']
}

Table CourseOfferings {
  id int [pk, increment]
  course_id int [not null, ref: > Courses.id]
  term_id int [not null, ref: > Terms.id]
  status varchar(20) [not null, default: 'Open']
  indexes { (course_id, term_id) [unique] }
}

Table CourseClasses {
  id int [pk, increment]
  offering_id int [not null, ref: > CourseOfferings.id]
  class_code varchar(20) [not null, unique]
  lecturer_id int [not null, ref: > Lecturers.id]
  room varchar(50) [not null]
  day_of_week int [not null]
  start_time time [not null]
  end_time time [not null]
  capacity int [not null]
  status varchar(20) [not null, default: 'Open']
}

Table LecturersCourseParticipations {
  id int [pk, increment]
  lecturer_id int [not null, ref: > Lecturers.id]
  course_id int [not null, ref: > Courses.id]
  indexes { (lecturer_id, course_id) [unique] }
}

Table StudentCourseRequests {
  id int [pk, increment]
  student_id int [not null, ref: > Students.id]
  offering_id int [not null, ref: > CourseOfferings.id]
  status varchar(20) [not null, default: 'Selected']
  selected_at datetime2 [not null]
  locked_at datetime2
  indexes { (student_id, offering_id) [unique] }
}

Table StudentClassRequests {
  id int [pk, increment]
  course_request_id int [not null, ref: > StudentCourseRequests.id]
  student_id int [not null, ref: > Students.id, note: 'must match the parent student']
  class_id int [not null, ref: > CourseClasses.id]
  status varchar(20) [not null, default: 'Selected']
  selected_at datetime2 [not null]
  locked_at datetime2
  indexes { (student_id, class_id) [unique] }
}

Table StudentEnrollments {
  id int [pk, increment]
  course_request_id int [not null, ref: > StudentCourseRequests.id, note: 'must match the class request parent']
  class_request_id int [not null, ref: > StudentClassRequests.id]
  status varchar(20) [not null, default: 'Verified']
  progress_score decimal(5,2)
  final_score decimal(5,2)
  letter_grade varchar(5)
  indexes { (course_request_id, class_request_id) [unique] }
}
```

SQL permits 0–5 credits. Manager catalog writes accept 1–5. The stored offering and class domains include `Open`, `Ongoing`, `Close` and `Closed`. Use the API's narrower accepted values for writes. Enrollment states are Verified, Studying, Completed and Dropped. The timetable excludes Dropped. History uses `is_current = 0` independently of registration deadlines.

## 5. SQL query guide

These identifiers describe teaching exercises and checks. Only the six reports in section 6 are Manager report routes. See [functions](../database/script/06_functions.sql), [views](../database/script/07_views.sql), [procedures and triggers](../database/script/08_procedures_triggers.sql) and [analytics](../database/script/09_reports_analytics.sql).

| IDs | Questions in order |
| --- | --- |
| Q01–Q04 | Student profiles, active catalog, term offerings with class counts, classes with schedules and lecturers |
| Q05–Q09 | Eligible lecturers, unassigned participants, request progress, timetable, class roster |
| Q10–Q15 | Occupancy including empty classes, low availability, offering demand, locked courses without classes, drafts without enrollment, students without requests |
| Q16–Q20 | Course and credit totals, transcripts, class exam statistics, credit-weighted exam ranking, highest demand including ties |
| Q21–Q26 | Capacity and fill rates, lecturer workload, schedule overlap, changes across terms, integrity checks, transactional seat confirmation |

### Example queries

Bind the required identifiers before running these examples. For Q10 count the nullable enrollment key to preserve empty classes. For Q12 keep a zero denominator null and avoid multiplying requests by all classes of the offering. Q19 ranks final exam results only. Q25 illustrates one violation. The complete `dbo.vw_IntegrityIssues` view should return zero rows on a fresh seed.

#### Q05 Eligible lecturers

```sql
SELECT l.id AS lecturer_id, l.lecturer_code, u.full_name
FROM LecturersCourseParticipations p
JOIN Lecturers l ON l.id = p.lecturer_id
JOIN Users u ON u.id = l.id
WHERE p.course_id = @course_id AND u.status = 'Active'
ORDER BY u.full_name;
```

#### Q07 Registration progress

```sql
SELECT cr.id AS course_request_id, c.course_code, c.title,
       cr.status AS course_request_status, cr.locked_at AS course_locked_at,
       xr.id AS class_request_id, cl.class_code,
       xr.status AS class_request_status, e.id AS enrollment_id,
       e.status AS enrollment_status
FROM StudentCourseRequests cr
JOIN CourseOfferings o ON o.id = cr.offering_id
JOIN Courses c ON c.id = o.course_id
LEFT JOIN StudentClassRequests xr ON xr.course_request_id = cr.id
LEFT JOIN CourseClasses cl ON cl.id = xr.class_id
LEFT JOIN StudentEnrollments e ON e.class_request_id = xr.id
WHERE cr.student_id = @student_id AND o.term_id = @term_id;
```

#### Q08 Confirmed schedule

```sql
SELECT e.id AS enrollment_id, c.course_code, c.title,
       cl.id AS class_id, cl.class_code, cl.room, cl.day_of_week,
       cl.start_time, cl.end_time, u.full_name AS lecturer_name
FROM StudentEnrollments e
JOIN StudentClassRequests xr ON xr.id = e.class_request_id
JOIN StudentCourseRequests cr ON cr.id = xr.course_request_id
JOIN CourseClasses cl ON cl.id = xr.class_id
JOIN CourseOfferings o ON o.id = cl.offering_id
JOIN Courses c ON c.id = o.course_id
JOIN Lecturers l ON l.id = cl.lecturer_id
JOIN Users u ON u.id = l.id
WHERE cr.student_id = @student_id AND o.term_id = @term_id
  AND e.status IN ('Verified', 'Studying', 'Completed')
ORDER BY cl.day_of_week, cl.start_time;
```

#### Q10 Class occupancy

```sql
SELECT cl.id AS class_id, cl.class_code, cl.capacity,
       COUNT(e.id) AS enrolled_count,
       cl.capacity - COUNT(e.id) AS remaining_seats
FROM CourseClasses cl
JOIN CourseOfferings o ON o.id = cl.offering_id
LEFT JOIN StudentClassRequests xr ON xr.class_id = cl.id
LEFT JOIN StudentEnrollments e ON e.class_request_id = xr.id
WHERE o.term_id = @term_id
GROUP BY cl.id, cl.class_code, cl.capacity;
```

#### Q12 Demand and conversion

```sql
SELECT o.id AS offering_id, c.course_code, c.title,
       COUNT(cr.id) AS total_course_requests,
       COUNT(CASE WHEN cr.status = 'Locked' THEN 1 END) AS locked_requests,
       COUNT(e.id) AS enrolled_count,
       CAST(100.0 * COUNT(e.id) /
          NULLIF(COUNT(CASE WHEN cr.status = 'Locked' THEN 1 END), 0)
          AS decimal(5,2)) AS conversion_percent
FROM CourseOfferings o
JOIN Courses c ON c.id = o.course_id
LEFT JOIN StudentCourseRequests cr ON cr.offering_id = o.id
LEFT JOIN StudentClassRequests xr ON xr.course_request_id = cr.id
LEFT JOIN StudentEnrollments e ON e.class_request_id = xr.id
WHERE o.term_id = @term_id
GROUP BY o.id, c.course_code, c.title;
```

#### Q13 Locked courses without a class request

```sql
SELECT cr.id AS course_request_id, cr.student_id, c.course_code
FROM StudentCourseRequests cr
JOIN CourseOfferings o ON o.id = cr.offering_id
JOIN Courses c ON c.id = o.course_id
WHERE cr.status = 'Locked' AND o.term_id = @term_id
  AND NOT EXISTS (
      SELECT 1 FROM StudentClassRequests xr
      WHERE xr.course_request_id = cr.id
  );
```

#### Q19 Credit-weighted exam ranking

```sql
WITH Scores AS (
    SELECT cr.student_id,
           CAST(SUM(e.final_score * c.credits) /
                NULLIF(SUM(c.credits), 0) AS decimal(9,4)) AS weighted_score
    FROM StudentEnrollments e
    JOIN StudentClassRequests xr ON xr.id = e.class_request_id
    JOIN StudentCourseRequests cr ON cr.id = xr.course_request_id
    JOIN CourseClasses cl ON cl.id = xr.class_id
    JOIN CourseOfferings o ON o.id = cl.offering_id
    JOIN Courses c ON c.id = o.course_id
    WHERE o.term_id = @term_id AND e.status = 'Completed'
      AND e.final_score IS NOT NULL
    GROUP BY cr.student_id
)
SELECT s.student_id, u.full_name, s.weighted_score,
       DENSE_RANK() OVER (ORDER BY s.weighted_score DESC) AS score_rank
FROM Scores s JOIN Users u ON u.id = s.student_id
ORDER BY score_rank, s.student_id;
```

#### Q25 Mismatched offerings

```sql
SELECT xr.id AS class_request_id, cr.offering_id AS requested_offering_id,
       cl.offering_id AS actual_offering_id
FROM StudentClassRequests xr
JOIN StudentCourseRequests cr ON cr.id = xr.course_request_id
JOIN CourseClasses cl ON cl.id = xr.class_id
WHERE cr.offering_id <> cl.offering_id;
```

## 6. API contract

All paths below use `/api/v1`. The separate `GET /health` checks SQL connectivity. See [Swagger UI](http://localhost:8000/docs) for request models, response fields, query parameters and legacy routes. The [README](../README.md#api-endpoints) covers account creation, catalog writes and compatibility details.

### Authentication and access

`POST /auth/login` accepts email and password. Send the issued token as `Authorization: Bearer <token>`. `GET /auth/me` returns the signed-in user. Resolve ownership from that identity. Student reads and writes are limited to the student's own records. Manager privileges do not include registration on behalf of a student.

`GET /lecturers` returns public lecturer details and participating courses. It supports literal search and sorting by department, name or code. `GET /courses/{course_id}/lecturers` lists eligible contacts. The directory role in [script 10](../database/script/10_security_roles.sql) is a SQL permission set. Manage its membership separately from application roles.

### Student workflow

| Method and path | Inputs and behavior |
| --- | --- |
| GET `/courses/offerings` | Find current open offerings for active courses. |
| GET, POST `/student/course-requests` | List requests or submit `offering_id`. With `term_id`, `term_credits` covers the entire term before search and pagination. |
| DELETE `/student/course-requests/{id}` | Remove a Selected course during the course window. |
| GET `/offerings/{offering_id}/classes` | Compare classes and remaining seats. |
| GET, POST `/student/class-requests` | List requests or submit `course_request_id` and `class_id` after course confirmation. |
| PATCH, DELETE `/student/class-requests/{id}` | Replace the class using `class_id` or remove a draft during the class window. |
| GET `/student/schedule` | Supply `term_id` for confirmed weekly meetings. |
| GET `/student/history` | Filter non-current results by term, course or grades. |
| GET `/student-enrollments/me` | Read the legacy enrollment array. |

### Lecturer workflow

`GET /lecturer/classes` lists teaching assignments. `GET /lecturer/classes/{id}/students` reads the assigned roster. Participation alone grants neither roster nor grade access.

`PATCH /lecturer/enrollments/{id}/grade` accepts `progress_score` and `final_score`. Omitted fields retain their value. Explicit null clears a draft score. The client cannot supply `letter_grade`. Read the stored result after the trigger. Then call `POST /lecturer/enrollments/{id}/complete`. Repeating completion returns the completed record. Missing grades, attempts to grade Dropped enrollments and edits to Completed results are conflicts.

### Manager workflow

Use `/manager/users` for accounts and `/manager/departments`, `/manager/terms`, `/manager/courses`, `/manager/offerings` and `/manager/classes` for academic data. Add participation through `POST /manager/courses/{course_id}/lecturers` before assigning a class with `PUT /manager/classes/{class_id}/lecturer`. The portal's CSV and XLSX imports call the same creation endpoints one row at a time. A failed row does not undo earlier successes.

The [six Manager reports](../README.md#manager-reports) require `term_id`. Preserve empty classes, zero scores, null grades and ranking ties. Aggregate independent one-to-many joins separately. Use `NULLIF` for zero denominators.

### Responses and errors

Paged lists return `items`, `total`, `limit` and `offset`. Default limit is 20 and maximum is 100. Apply filters before pagination and use a stable tie-breaker. Legacy arrays retain their existing shape. Send UTC instants in ISO 8601 and local class times as time values.

Creation normally returns 201, reads and updates 200 and successful deletion 204 without a body. Business errors use `{"error":{"code":"REGISTRATION_CLOSED","message":"Registration is closed","details":{}}}`. Preserve endpoint-specific validation and legacy responses.

| HTTP | Meaning |
| --- | --- |
| 401 | Missing or invalid identity |
| 403 | Wrong role or lecturer outside the assignment |
| 404 | Missing resource or another student's private request |
| 409 | Conflict such as `REGISTRATION_CLOSED`, `CREDIT_LIMIT_EXCEEDED`, `SCHEDULE_CONFLICT`, `RESOURCE_IN_USE` or `GRADE_INCOMPLETE` |
| 422 | Invalid fields, values or score precision |

## 7. Acceptance checks

The following cases define review targets. Run the [documented tests](../README.md#tests) to establish coverage for a specific checkout.

| Cases | Expected behavior in case order |
| --- | --- |
| T01–T03 | Reject duplicate emails and codes, duplicate relationships, invalid foreign keys, states and capacities. |
| T04–T07 | Roll back failed profile creation, reject inactive or mismatched accounts, reject ineligible assignments and protect used participation. |
| T08–T12 | Reject duplicate or closed selections, isolate course confirmation by term, reject unlocked or mismatched parents, prevent a second child and allow a draft switch without taking a seat. |
| T13–T16 | Create one Verified enrollment, serialize two contenders for the last seat, roll back an insert failure and return the same enrollment on retry. |
| T17–T20 | Protect locked requests, reject capacity below occupancy, detect overlaps at selection and confirmation and enforce student ownership. |
| T21–T23 | Reject another lecturer, out-of-range or overprecise scores, premature completion and changes to final grades. |
| T24–T27 | Count empty classes as zero despite drafts, retain historical results, return zero integrity issues on fresh seed and reject inconsistent request timestamps. |
| T28–T31 | Check term switching and window boundaries, immutable weights, deadline and credit races, empty reports, nulls, zeros and ties. |

## 8. Definition of done

Verify the affected API, SQL and portal behavior. Check negative permissions, failure rollback, concurrency where relevant and unchanged historical results. Report the exact suites run, skipped cases and unresolved conflicts. Verify the [seed checks](../database/tests/hust_seed.sql) before changing a newly seeded demo.

## 9. Limits and open decisions

The schema represents one weekly meeting and one lecturer per class. No public workflow defines transitions to Studying or Dropped. Do not infer these transitions from dates. Automatic scheduling, official GPA, tuition, post-confirmation cancellation, approval history and grade auditing remain outside this scope. Existing databases with older schemas require an independently reviewed upgrade plan.
