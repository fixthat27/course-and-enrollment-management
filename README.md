# University Course & Enrollment Management

**SOICT · Semester 20261 · Class 171192 · Team 5**

Instructor Nguyễn Hồng Phương

| Team member | Student ID | Responsibility |
|---|---|---|
| Nguyễn Duy Tân | 202417194 | Team leader, schema, catalog, reports and portal |
| Phùng Đức Thịnh | 202417200 | Identity, account management and access control |
| Nguyễn Minh Trí | 202417206 | Course registration, schedule and academic history |
| Nguyễn Nam Khánh | 202417136 | Class registration, enrollment and grading |

[Presentation](presentation/final/Course-Enrollment.pptx) · [PDF backup](presentation/final/Course-Enrollment.pdf)

[Chen ERD](design/ERD.png) · [Relational diagram](design/Relational%20database.png) · [Relational schema](presentation/final/schema.md) · [Demo checklist](presentation/final/demo.md) · [SRS 1.2](docs/Course_Enrollment_Management_1.2.md) · [Integration handoff](docs/INTEGRATION_HANDOFF.md)

The [25 portal screenshots](presentation/final/screenshots/), slides and [test results](presentation/final/demo.md#evidence-and-exceptions) use [application revision e9a55fc](https://github.com/fixthat27/course-and-enrollment-management/tree/e9a55fc4271550a65b48236a8ce475fe2a7edf4d) with a freshly populated SQL Server 2022 database. The registration windows depend on the seed time.

## Overview

A student may want a course before knowing which class fits their timetable. Counting every tentative choice as a seat would distort capacity reports. This academic portal keeps course demand, class choices and confirmed enrollments separate, so staff can trace a grade back to the student, class and term.

FastAPI backend for managing courses and user enrollment with SQL Server persistence.

The academic portal uses plain HTML, CSS, JavaScript and Bootstrap 5.3.3. FastAPI serves it from the same origin at `/ui/`.

## Features

- User management (CRUD): list, get, create, update users
- Authentication: login endpoint issuing JWT access tokens
- Password hashing with `pwdlib` (argon2id)
- SQL Server database access via `pyodbc`
- Health check endpoint

## Manager bulk import

Open Course catalog, Course offerings or Course classes and choose **Import file**. Download the CSV template for that screen. Fill it in and save as UTF-8 CSV (comma or semicolon) or Excel .xlsx. Use the first worksheet, plain values and text-formatted codes to keep leading zeros. Maximum 500 data rows and 2 MB per file. For large or unsupported workbooks, export the sheet as CSV.

1. Create courses with the existing department name. Leave both weights blank for 50/50 or provide both as decimals totaling 1.00.
2. Open offerings by course code, academic year and semester. The term must already exist.
3. Create classes against open offerings using eligible lecturer codes. Use weekdays 1–7 starting Monday and enter `first_period` and `last_period` in order within one shift (1–6, 7–12 or 13–14). Use the same number for a single period. The form and importer map periods to local times (UTC+7) before sending the request. Files with clock-time columns must be converted to the period template. For offerings and classes, blank status defaults to Open.

Review the preview before confirming. The browser reads the file locally and sends one Manager POST per ready row. Server checks still apply. Successful rows stay saved if another row fails. Leaving the screen stops further submissions. Check the list before retrying and submit only missing rows.

Run the frontend unit tests from the repository root with `node --test backend/tests/frontend/*.test.mjs` (Node 22.7+). The standalone HTML tests in `backend/tests/frontend/` use simulated API responses. Load them over HTTP with the repository-relative module paths preserved and check for PASS.

## Tech stack

- Python 3.11+
- FastAPI
- pydantic v2
- SQL Server (pyodbc)
- python-jose (JWT)
- pwdlib (password hashing)
- python-dotenv

## Project structure

```text
backend/
├── app/
│   ├── main.py           # FastAPI application
│   ├── api.py            # /api/v1 feature router registry
│   ├── shared/           # SQL Server infrastructure, common validation and errors
│   └── modules/
│       ├── identity/     # auth, manage_user
│       ├── courses/      # catalog, offerings, class, participation
│       ├── facility/     # department, term
│       ├── registration/ # course, class, confirmation
│       ├── enrollment/
│       └── reports/      # Manager analytics
├── requirements.txt
└── tests/
database/
├── script/
├── migrations/
└── tests/
frontend/
├── index.html            # Portal entry point
├── app.js                # Session, navigation and screen wiring
├── shared/               # HTTP client, session, lists, accounts and grade schema
├── student/              # Registration, sidebar and history
├── lecturer/             # Class selection, roster and grade entry
├── manager/              # Management forms, class periods and reports
│   └── imports/          # Upload UI, import API, row validation and spreadsheet parsing
├── styles/               # Portal CSS
└── vendor/               # Local Bootstrap CSS
```

Larger frontend screens are split by responsibility:

| File | Responsibility |
| --- | --- |
| `*-api.js` | Requests to the backend: paths, methods and payload wrappers |
| `*-schema.js` | Form checks, payload conversion and display rules. No DOM or requests, so Node can test them |
| `*-view.js` | Build DOM elements from data and callbacks. No requests |
| `registration.js`, `management.js`, `teaching.js` | Controllers: load data, connect the parts, handle saving, errors and timers |

The [backend skill](docs/skills/course-enrollment-audit/SKILL.md) describes layer responsibilities and documentation standards. The [refactor map](docs/BACKEND_REFACTOR_MAP.md) lists the old and new locations of backend symbols.

## Setup

### 1. Database

For a new isolated demo only, first verify that `CourseEnrollmentManagement` does not exist. Script 01 can select an existing database. Never run the seed against a populated database. For a fresh local database, run the following in one SQLCMD session from the repository root. Enable quoted identifiers with the `-I` flag for filtered indexes. The first script selects the database for the remaining scripts.

```sql
:r database/script/01_database.sql
:r database/script/02_tables.sql
:r database/script/03_constraints.sql
:r database/script/04_indexes.sql
:r database/script/05_data.sql
:r database/script/06_functions.sql
:r database/script/06_functions_khanh.sql
:r database/script/06_functions_thinh.sql
:r database/script/07_views.sql
:r database/script/07_views_khanh.sql
:r database/script/07_views_thinh.sql
:r database/script/08_procedures_triggers.sql
:r database/script/08_procedures_triggers_khanh.sql
:r database/script/09_reports_analytics.sql
:r database/script/10_security_roles.sql
GO
```

For SQL Server 2017+ use compatibility level 110 or higher for the analytics views. Use synthetic demo accounts only on an isolated database. The seed creates 305 departments, 946 users (303 managers, 306 lecturers and 337 students), 288 terms, 320 courses, 340 offerings, 346 classes and 427 enrollments. The 285 extra historical terms cover 1930–2024 and have no registration windows. Each of the 300 new sections has one lecturer and one student. Sample names mix English and Vietnamese, and catalog entries are in English. It opens two real UTC windows relative to the time the script runs. A Manager can change the dates in **Terms**.

#### Existing local database

If the database already has the term windows and course weights, check the objects below before starting FastAPI. Install missing objects in the 06–10 order above, including the files with author suffixes. Script 10 grants access to the directory role. Manage role membership separately. Do not rerun the seed or the column migration on an up-to-date schema.

| Object | Script |
| --- | --- |
| dbo.fn_StudentTermCredits | database/script/06_functions.sql |
| dbo.fn_GetLecturerClasses, dbo.fn_CalcWeightedScore, dbo.fn_ScoreToLetterGrade | database/script/06_functions_khanh.sql |
| dbo.fn_RemoveVietnameseDiacritics | database/script/06_functions_thinh.sql |
| dbo.vw_StudentTranscript | database/script/07_views.sql |
| dbo.vw_ClassOccupancy | database/script/07_views_khanh.sql |
| dbo.vw_PublicLecturers | database/script/07_views_thinh.sql |
| dbo.sp_LockCourseRequestsByTerm | database/script/08_procedures_triggers.sql |
| dbo.trg_StudentEnrollments_CalcLetterGrade, dbo.sp_LockClassRequest | database/script/08_procedures_triggers_khanh.sql |
| cem_directory_reader | database/script/10_security_roles.sql |

Missing objects can cause HTTP 500 on registration, history, directory or teaching pages. The grading trigger computes letter grades when component scores change.

#### Upgrading an older schema

1. Take a full backup and verify that it restores to a separate test database. Stop writers during the upgrade. Keep the old application and backup until verification is complete.
2. Do not rerun 01–05. Review [the upgrade script](database/migrations/001_term_windows_course_weights.sql) against the old DDL. In a local copy set @current_term_id to a verified existing ID or set @close_all=1 to deliberately leave no current term. Supply one approved weight pair per course_code in #CourseWeights, including inactive and graded courses. No fallback weights are assigned.
3. Run the whole migration batch once in the target database, outside any other transaction. It checks the mapping, backfills nullable columns, converts them to NOT NULL without defaults, and installs checks and indexes. A missing mapping aborts the upgrade. Existing grades and request states stay unchanged. Compare historical grades with the approved mapping and investigate differences separately.
4. Apply all scripts 06–10 in the order listed above. Check that `SELECT * FROM dbo.vw_IntegrityIssues` returns no rows. Verify the selected term before enabling the new application. Both windows start closed on upgraded databases. Without a current term every term matches the history filter. Configure the intended dates in **Terms** using Vietnam time.
5. On failure after commit, stop writes, restore the verified backup to an isolated database and validate it before switching back to the previous app. Never use the demo seed as recovery.

### 2. Backend

Copy the repository's `.env.example` to `.env` in the repository root:

```
DB_SERVER=localhost\SQLEXPRESS
DB_NAME=CourseEnrollmentManagement
DB_DRIVER=ODBC Driver 18 for SQL Server
DB_TRUST_SERVER_CERTIFICATE=yes
DB_WINDOWS_AUTH=true

SECRET_KEY=
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

For a local demo, an empty or missing key or the old example value generates a random key per process. Restarting the backend invalidates those sessions. For multiple workers or persistent sessions, run `python -c "import secrets; print(secrets.token_urlsafe(32))"` once and store the result as `SECRET_KEY` in the private environment shared by those workers. Keep it out of Git.

#### Basic security checks

- SQL Injection (slide deck 5, p. 10). Bind values with pyodbc placeholders such as `WHERE u.email = ?`. Choose column names and sort orders from fixed server-side lists.
- SQL Server permissions (slide deck 11, pp. 29 and 36). Run [security_permissions.sql](database/tests/security_permissions.sql) as the backend login in the application database. Check that all three flags are zero. With Windows authentication, the backend uses the account running the process. Use a dedicated account with a custom role granting only the required reads, writes and procedure calls. Reserve administrative accounts for setup. The existing `cem_directory_reader` role covers only directory access.

#### Install dependencies and run

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

On macOS install Microsoft ODBC Driver 18 and unixODBC. Use a reachable SQL Server or an existing SQL Server container. For the prepared local container set `DB_SERVER=127.0.0.1,15431`, `DB_WINDOWS_AUTH=false` and supply `DB_USER` and `DB_PASSWORD` privately in the root .env. From the repository root run the following commands.

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The API is available at `http://localhost:8000`. Swagger UI at `/docs`.

### Open the portal and demo FR-13

Start Uvicorn and open the [academic portal](http://localhost:8000/ui/). FastAPI serves Bootstrap locally for offline demos. The UI calls `/api/v1`, stores the bearer token in the tab's `sessionStorage`, and checks `GET /auth/me` after login and on reload. Signing out clears the tab's session.

Use the demo password documented at the top of the seed script. These addresses belong to the new seed only.

- **Manager** — demo1@example.org. Edit Terms to switch the current period or set course and class windows in UTC+7. Leave both boundaries blank to close a phase. New terms must follow the current term. Both windows accept dates and times to the minute. Registration closes at the exact end time, including when it falls on the same day. In Course catalog, use Lecturers to manage participation. Assign changes the existing class through PUT. Old records separates non-active accounts, inactive courses, unavailable offerings/classes and past terms from current and future records. Reports provides demand, capacity, enrollment, workload, score distributions and rankings.
- **Student** — demo45@example.org starts with no requests. Select in Course offerings and review or remove in Course requests. After automatic course confirmation, open Class requests to [select, switch or remove a class](docs/CLASS_REGISTRATION.md). IT3020-02 overlaps IT3011-01. IT3020-03 starts when IT3011-01 ends. demo18@example.org has a class draft in IT3011. demo16@example.org has prior-term grades for testing the history contract. Use lowercase email addresses.
- **Lecturer** — demo4@example.org. In Classes or Old records, select an assigned class on the left to see its roster. Save each student's scores before choosing Complete. Completed grades are read-only. See the assignment and grade endpoints in the [integration handoff](docs/INTEGRATION_HANDOFF.md).

### Current API coverage

The catalog, current offerings, Manager CRUD, participation, assignment, both basic registration phases, the student schedule and history, six reports and legacy enrollment reads are registered. The portal uses the lecturer directory, teaching assignments, roster, grading and completion APIs. The directory accepts sort=department (default), name or code and returns an empty courses array for lecturers without assignments. The legacy array endpoints /student-enrollments and /student-enrollments/me are still available.

**Registration deadlines** — Run FastAPI with lifespan enabled. The worker checks the current term on startup and every 10 seconds. It confirms courses at course_reg_end and assigns seats at class_reg_end in selected_at, id order. Switching changes priority. Full classes leave requests Selected. Keep the term current until processing finishes. NULL windows do not trigger confirmation. Manual lock endpoints have been removed. The backend enforces the 25-credit limit on selection and again on confirmation. A student whose selection fails any check stays Selected as a whole. See the [owner and DTO checklist](docs/INTEGRATION_HANDOFF.md).

### Manager reports

GET /api/v1/manager/reports/{report} requires a Manager token and term_id. All reports return items, total, limit and offset. Use class-capacity for every class, course-demand for conversion and changes since the previous offering, enrollments with optional status, lecturer-workload for all lecturers, grade-statistics for final exam statistics per class and grade-rankings for credit-weighted final exam rankings of completed enrollments. The last two reports use final_score. They do not calculate the course letter grade.

### Tests

From `backend/`, run `.\.venv\Scripts\python -m pytest tests/unit -q` for unit tests. To include the SQL Server integration tests, run the following in a separate PowerShell session from `backend/`. Prepare an empty, dedicated local SQL Server database named `CEM_Courses_Test`. The Courses fixture checks the database name and emptiness, applies scripts 02–09, in a transaction, and rolls back after each case. Run the [registration suite](docs/CLASS_REGISTRATION.md) separately on its own test database.

```powershell
$env:DB_SERVER = '.\SQLEXPRESS'
$env:DB_NAME = 'CEM_Courses_Test'
$env:DB_WINDOWS_AUTH = 'true'
$env:COURSE_SQL_TESTS = '1'
.\.venv\Scripts\python -m pytest tests/integration/test_courses_sqlserver.py tests/integration/test_lecturer_directory_sqlserver.py -q
```

For the complete SQL test matrix run `python -m pytest tests/integration -q` from backend twice, in separate shells with the test connection configured. Enable only one flag at a time.

- `COURSE_SQL_TESTS=1` uses the empty local `CEM_Courses_Test`. The tested Docker server name was `127.0.0.1\MSSQLSERVER,15431`.
- `REGISTRATION_SQL_TESTS=1` uses a disposable local `CEM_Registration_Test`. Select that database explicitly, skip script 01 and run scripts 02–10 including the seed and member scripts once on a new empty database. These tests commit data across sessions. Keep them separate from the live demo.

## API endpoints

### Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Database connectivity check |

### Authentication

| Method | Path | Body | Description |
|--------|------|------|-------------|
| POST | `/api/v1/auth/login` | `LoginRequest` | Validate credentials, return JWT access token |

Request body:

```json
{
  "email": "admin@edu.vn",
  "password": "yourpassword"
}
```

The response contains the bearer token and the public user record. Use the token in the `Authorization: Bearer <token>` header.

### Users

Account management requires a Manager token. Use `/api/v1/manager/users` for new clients. The `/api/v1/users` routes are deprecated.

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/manager/users` | Search accounts with pagination |
| GET | `/api/v1/manager/users/{user_id}` | Get a user by ID |
| POST | `/api/v1/manager/users` | Create an account and its role profile |
| PATCH | `/api/v1/manager/users/{user_id}` | Partially update a user |

Example Student payload for `POST /api/v1/manager/users`

```json
{
  "personal_email": "new@example.org",
  "full_name": "New User",
  "role": "Student",
  "status": "Active",
  "profile": {}
}
```

For Student and Lecturer creation, send `personal_email` as the one-time SMTP recipient. Omit `email`, `password` and profile codes. The server issues a login email and random password, then emails them after commit. The response contains the login email. Lecturers require `profile.department_id` for a department with a valid email. Students default to Active, Undergraduate and the current admission year in Vietnam.

Student codes use SV followed by the year and five digits. Lecturer codes use `GVXXXX`. Both are read-only. Omit `profile.student_code` and `profile.lecturer_code` from PATCH or the entire request returns 422. Managers still provide `email` and `password` at creation and can edit `manager_code`. Omitted Manager codes use `MGRXXXX`, continuing from existing numeric suffixes including legacy `MGR003`. Click the header avatar to see your own profile.

### Courses

All catalog and facility routes require an active bearer identity. **Existing clients must send a token.** All writes, including legacy routes, require Manager. The two legacy collections retain array responses and text filters. Students and Lecturers see active courses and open offerings in those collections. The catalog also accepts `q` and `department_id`.

| Manager endpoint under `/api/v1` | Contract |
| --- | --- |
| `/manager/departments`, `/manager/terms`, `/manager/courses`, `/manager/offerings`, `/manager/classes` | GET and POST on each collection. GET, PATCH and DELETE by ID. Lists return `items, total, limit, offset` with default 20 and maximum 100. Authenticated users also have GET `/departments` and `/terms`. |
| `/manager/courses/{course_id}/lecturers` | GET participants with eligibility. POST `{"lecturer_id":4}` to add one active participant. DELETE by appending `/{lecturer_id}` when unused. |
| `/manager/classes/{class_id}/lecturer` | PUT `{"lecturer_id":4}` to assign a participant. Repeating the current assignment is safe. |

Both course creation routes start Active and default to 50/50 if both weights are omitted. Otherwise provide progress_weight and final_weight, each in [0,1] with at most two decimal places and sum 1.00. Weights are permanent once created. Manager responses always return weights_locked=true. Both PATCH routes reject changed weights (409 RESOURCE_IN_USE) and accept unchanged values. Only an unreferenced course can be deleted and recreated with new weights. Existing upgraded databases need only the trg_Courses_ProtectWeights batch from 08_procedures_triggers.sql for this rule. Use `credit` (1–5) for Manager catalog writes. The legacy course API uses `credits`. Manager class creation takes `offering_id`, `class_code`, `lecturer_id`, `room`, `day_of_week` (1–7), `start_time`, `end_time`, `capacity` (1–800) and optional `status` (Open or Closed). The portal uses the [teaching periods](https://ctt.hust.edu.vn/DisplayWeb/DisplayBaiViet?baiviet=33321) for new or changed schedules. Editing other fields preserves existing times. The API accepts start and end times in whole minutes (UTC+7). The end must be later on the same day. Overlapping teaching assignments in the same term are rejected with 409 SCHEDULE_CONFLICT. Use PATCH for other edits and PUT for reassignment. Once any enrollment exists, the lecturer, weekday and start/end times are locked. Every enrollment counts toward minimum capacity.

Errors use `{"error":{"code":"CAPACITY_TOO_SMALL","message":"…","details":{}}}`. Missing authentication returns 401, insufficient permissions 403, missing records 404, conflicts 409 and invalid payloads 422. An in-use department cannot be deleted even when the underlying profile FK uses SET NULL.

#### Legacy course routes

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/courses` | List courses by department by default. Combine `course_code`, `course_title`, `department_name` (literal substrings). |
| GET | `/api/v1/courses/{course_id}` | Get a course by ID |
| POST | `/api/v1/courses` | Create a new course |
| PATCH | `/api/v1/courses/{course_id}` | Partially update a course |
| DELETE | `/api/v1/courses/{course_id}` | Delete a course |

The courses router also serves the following resources under `/api/v1/courses`.

| Resource | Collection | By ID |
| --- | --- | --- |
| `/offerings` | GET, POST | GET, PATCH, DELETE |
| `/classes` | POST | GET, PATCH, DELETE |
| `/lecturer-participations` | POST | GET, PATCH, DELETE |
| `/terms` | | GET |

`GET /api/v1/courses/offerings` accepts the optional `course_code`, `course_title`, `department_name` and `term` filters. All supplied filters must match. Text filters use case-insensitive SQL `LIKE`. The term filter matches part of the displayed term code (e.g. `2026` matches `20261`).

POST an offering with `{"course_id": 1, "term_id": 2}`. Status defaults to `Open`. PATCH accepts any supplied subset of `course_id`, `term_id` and `status`. List, detail, POST and PATCH return the same fields per offering: `id`, `course_id`, `term_id`, `department_id`, `academic_year`, `semester`, `course_code`, `course_name`, `description`, `credits`, `department_name`, `course_status`, `term`, `is_current`, `status` and `class_count`. The `term` field combines the academic year and semester. The count includes closed classes and is zero for an empty offering.

Use GET /api/v1/courses/{course_id}/lecturers for eligible public contacts. The exact lecturer-name search filter has been removed. The legacy write payloads below retain their lecturer field. For Students, GET /courses/offerings returns Active/Open rows in the current term, prioritizing the signed-in student's department in department mode. Manager lists support q on courses, classes and offerings. Catalog, offerings, Manager classes, users, course lecturers, requests and history accept `sort=department` (default), `name` or `code`. Ordering is ascending before pagination, with ID as the final tie-breaker. Classes use course title or class code. Requests use course title or course code. History sorts within each term, newest terms first. Term lists take sort=academic_year or sort=semester, term and is_current. See [§6.9](docs/Course_Enrollment_Management_1.2.md#69-contract-màn-hình-đọc-dữ-liệu-và-báo-cáo).

To register several courses for one lecturer, POST their full name in `lecturer` and two parallel arrays, `course_id` (string IDs) and `course_name` (matching catalog titles). Each pair creates one row in `dbo.LecturersCourseParticipations`. The command requires one identifiable active lecturer and rolls back the entire batch on a conflict. The response lists the submitted courses in order and returns the first pair's ID. GET, PATCH and DELETE by participation ID each address one pair. A class assignment protects its lecturer-course pair from replacement or deletion.

Class requests use `course_offering_id`, a lecturer name, an English weekday and `HH:mm` times. The module resolves the lecturer to an eligible account and stores `offering_id`, `lecturer_id` and a weekday from 1 (Monday) to 7 (Sunday). API class statuses `Active` and `Inactive` correspond to SQL `Open` and `Closed`. Other stored class statuses are returned as stored. Every enrollment occupies a seat, including `Dropped` and `Completed`. A capacity reduction must still cover all enrollments in the class.

`POST /api/v1/courses` request body:

```json
{
  "course_code": "DEMO101",
  "title": "Introduction to Databases",
  "description": "Fundamentals of relational databases",
  "credits": 3,
  "progress_weight": 0.4,
  "final_weight": 0.6,
  "department_id": 1,
  "status": "Active"
}
```

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DB_SERVER` | `localhost` | SQL Server host |
| `DB_NAME` | `CourseEnrollmentManagement` | Database name |
| `DB_USER` | `""` | SQL login (ignored with Windows auth) |
| `DB_PASSWORD` | `""` | SQL login password |
| `DB_DRIVER` | `ODBC Driver 18 for SQL Server` | ODBC driver name |
| `DB_TRUST_SERVER_CERTIFICATE` | `yes` | Trust server certificate |
| `DB_WINDOWS_AUTH` | `true` | Use Windows integrated auth |
| `SECRET_KEY` | Random per process | JWT signing key |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token TTL |

## License

[GNU GPL version 3](LICENSE)
