# Course & Enrollment Management

FastAPI backend for managing courses and user enrollment with SQL Server persistence.

The academic portal uses plain HTML, CSS, JavaScript and Bootstrap 5.3.3. FastAPI serves it from the same origin at `/ui/`.

## Features

- User management (CRUD): list, get, create, update users
- Authentication: login endpoint issuing JWT access tokens
- Password hashing with `pwdlib` (argon2id)
- SQL Server database access via `pyodbc`
- Health check endpoint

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
│       └── enrollment/
├── requirements.txt
└── tests/
database/
├── script/
└── tests/
frontend/                 # Role-based portal and local Bootstrap CSS
```

The [backend skill](docs/skills/course-enrollment-audit/SKILL.md) describes layer responsibilities and documentation standards. The [refactor map](docs/BACKEND_REFACTOR_MAP.md) lists the old and new locations of backend symbols.

## Setup

### 1. Database

For a fresh local database, run the following in one SQLCMD session from the repository root. Enable quoted identifiers with the `-I` flag for filtered indexes. The first script selects the database for the remaining scripts.

```sql
:r database/script/01_database.sql
:r database/script/02_tables.sql
:r database/script/03_constraints.sql
:r database/script/04_indexes.sql
:r database/script/05_data.sql
```

### 2. Backend

Create a `.env` in `backend/` based on `.env.example`:

```
DB_SERVER=localhost\SQLEXPRESS
DB_NAME=CourseEnrollmentManagement
DB_DRIVER=ODBC Driver 18 for SQL Server
DB_TRUST_SERVER_CERTIFICATE=yes
DB_WINDOWS_AUTH=true

SECRET_KEY=<change-me-in-production>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Install dependencies and run:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API is available at `http://localhost:8000`. Swagger UI at `/docs`.

### Open the portal and demo FR-13

Start Uvicorn and open the [academic portal](http://localhost:8000/ui/). FastAPI serves Bootstrap locally for offline demos. The UI calls `/api/v1`, stores the bearer token in the tab's `sessionStorage`, and checks `GET /auth/me` after login and on reload. Signing out clears the tab's session.

1. **Student** — Browse **Course catalog** and filter **Course offerings** by *Term code*. Use *Term ID* to filter **Course requests** and **Class requests**. In **Record lookup**, enter a class ID and optionally the expected offering ID from the course request. Look up a term by ID to see its academic year and semester. **History and grades** shows official enrollments. Look up an enrollment's class ID for its weekday, time and room.
2. **Lecturer** — Open **Class roster** and filter by class ID to see enrolled students and grades in the classes assigned to you.
3. **Manager** — Open **Accounts** to search by name, email, profile code, role or status. Use **Create account** to select a role and enter its profile code. Use **View / Edit** to update an account. PATCH sends only changed fields. Clearing the date of birth, gender, department ID or admission year sends `null`. Managers can also browse enrollments and catalog data, and look up classes, terms and lecturer participation by ID. Use **Departments** and **Terms** to prepare the catalog. In **Course catalog**, create the course and open **Lecturers** to add an active participant. Create an offering in **Course offerings**, then choose its lecturer and weekly meeting in **Course classes**. Use **Assign** to change the lecturer before enrollment. **Edit** also offers deletion for unused records.

For the two-stage registration demo, use a dedicated test database and a fresh Student account. Prepare two open classes for the same offering to demonstrate switching classes. The seed provides one class per offering. Use [Swagger UI](http://localhost:8000/docs) to sign in via `POST /auth/login`, authorize with the Student token, and select and lock the course. Then sign in to the portal as the same Student and use **Course requests → Choose class** to [select, switch, remove or lock a class](docs/CLASS_REGISTRATION.md).

| API step (relative to `/api/v1`) | What to verify |
| --- | --- |
| POST `/student/course-requests` with `offering_id`, then POST `/student/course-requests/lock` with `term_id` | Check `locked_count`. Refresh the requests screen to see the selected requests for that term marked `Locked`. |
| POST `/student/class-requests` with `course_request_id` and `class_id`, then PATCH `/student/class-requests/{id}` with the other class ID | Check the new class in the UI. A class from another offering returns `409 CLASS_OFFERING_MISMATCH`. |
| Confirm the class ID and POST `/student/class-requests/{id}/lock` | Check both `class_request` and `enrollment`, then open **History and grades**. After `409 CLASS_FULL`, use PATCH to choose another class while the request is still Selected. |
| Sign in as the assigned Lecturer | Filter **Class roster** by class ID to verify the enrollment. |

### Current API coverage

| Screen in specification 1.2 | Available routes and limitations |
| --- | --- |
| Catalog and offerings (§6.4, §6.9) | `GET /courses` and `GET /courses/offerings` return arrays. Offerings include `term` (a display code), `class_count` and `course_name`. They also include `course_id`, `term_id`, `department_id`, `academic_year` and `semester`. Filters that require a term ID use the database ID. |
| Classes, terms and schedules (§6.2, §6.4) | `GET /offerings/{offering_id}/classes` lists classes with schedules, lecturers and remaining seats. `GET /courses/classes/{class_id}` returns the offering ID, schedule, room and capacity. `GET /courses/terms/{term_id}` returns the academic year and semester. `GET /terms` lists terms. Student schedules remain unavailable. |
| Requests, history and roster (§6.5–6.9) | Both request lists return `{items,total,limit,offset}`. History uses `GET /student-enrollments/me` and the roster uses `GET /student-enrollments`. Both return arrays with limit/offset pagination. The UI displays `Verified` as **Enrolled**, null scores as **Not graded yet**, and zero as **0**. Grade entry and completion endpoints are unavailable. |
| Management and reports (§6.2, §6.7–6.9) | `/manager/users` enforces the Manager role for GET, POST and PATCH. Manager CRUD, participation and assignment are available. Demand, capacity and workload report endpoints remain unavailable. |

### Tests

From `backend/`, run `.\.venv\Scripts\python -m pytest tests/unit -q` for unit tests. To include the SQL Server integration tests, run the following in a separate PowerShell session from `backend/`. Prepare an empty, dedicated local SQL Server database named `CEM_Courses_Test`. The Courses fixture checks the database name and emptiness, applies scripts 02–05 in a transaction, and rolls back after each case. Run the [registration suite](docs/CLASS_REGISTRATION.md) separately on its own test database.

```powershell
$env:DB_SERVER = '.\SQLEXPRESS'
$env:DB_NAME = 'CEM_Courses_Test'
$env:DB_WINDOWS_AUTH = 'true'
$env:COURSE_SQL_TESTS = '1'
.\.venv\Scripts\python -m pytest tests/integration/test_courses_sqlserver.py -q
```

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
  "email": "new@edu.vn",
  "password": "Str0ng!Pass",
  "full_name": "New User",
  "role": "Student",
  "status": "Active",
  "profile": {"student_code": "DEMO001"}
}
```

### Courses

All catalog and facility routes require an active bearer identity. **Existing clients must send a token.** All writes, including legacy routes, require Manager. The two legacy collections retain array responses and text filters. Students and Lecturers see active courses and open offerings in those collections. The catalog also accepts `q` and `department_id`.

| Manager endpoint under `/api/v1` | Contract |
| --- | --- |
| `/manager/departments`, `/manager/terms`, `/manager/courses`, `/manager/offerings`, `/manager/classes` | GET and POST on each collection. GET, PATCH and DELETE by ID. Lists return `items, total, limit, offset` with default 20 and maximum 100. Authenticated users also have GET `/departments` and `/terms`. |
| `/manager/courses/{course_id}/lecturers` | GET participants with eligibility. POST `{"lecturer_id":4}` to add one active participant. DELETE by appending `/{lecturer_id}` when unused. |
| `/manager/classes/{class_id}/lecturer` | PUT `{"lecturer_id":4}` to assign a participant. Repeating the current assignment is safe. |

Use `credit` (1–5) for Manager catalog writes. The legacy course API uses `credits`. Manager class creation takes `offering_id`, `class_code`, `lecturer_id`, `room`, `day_of_week` (1–7), `start_time`, `end_time`, `capacity` (1–800) and optional `status` (Open or Closed). Use PATCH for other edits and PUT for reassignment. Once any enrollment exists, the lecturer, weekday and start/end times are locked. Every enrollment counts toward minimum capacity.

Errors use `{"error":{"code":"CAPACITY_TOO_SMALL","message":"…","details":{}}}`. Missing authentication returns 401, insufficient permissions 403, missing records 404, conflicts 409 and invalid payloads 422. An in-use department cannot be deleted even when the underlying profile FK uses SET NULL.

#### Legacy course routes

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/courses` | List courses in ID order. Combine `course_code`, `course_title`, `department_name` (SQL `LIKE`) and `lecturer_name` (full-name equality). |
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

POST an offering with `{"course_id": 1, "term_id": 2}`. Status defaults to `Open`. PATCH accepts any supplied subset of `course_id`, `term_id` and `status`. List, detail, POST and PATCH return the same fields per offering: `id`, `course_id`, `term_id`, `department_id`, `academic_year`, `semester`, `course_code`, `course_name`, `description`, `credits`, `department_name`, `course_status`, `term`, `status` and `class_count`. The `term` field combines the academic year and semester. The count includes closed classes and is zero for an empty offering.

`GET /api/v1/courses?lecturer_name=Nguyễn%20Văn%20An` returns courses linked through participation to lecturers with that full name. Courses appear even if the lecturer has no assigned class. Course writes accept `department_id` and the course response displays `department_name`.

To register several courses for one lecturer, POST their full name in `lecturer` and two parallel arrays, `course_id` (string IDs) and `course_name` (matching catalog titles). Each pair creates one row in `dbo.LecturersCourseParticipations`. The command requires one identifiable active lecturer and rolls back the entire batch on a conflict. The response lists the submitted courses in order and returns the first pair's ID. GET, PATCH and DELETE by participation ID each address one pair. A class assignment protects its lecturer-course pair from replacement or deletion.

Class requests use `course_offering_id`, a lecturer name, an English weekday and `HH:mm` times. The module resolves the lecturer to an eligible account and stores `offering_id`, `lecturer_id` and a weekday from 1 (Monday) to 7 (Sunday). API class statuses `Active` and `Inactive` correspond to SQL `Open` and `Closed`. Other stored class statuses are returned as stored. Every enrollment occupies a seat, including `Dropped` and `Completed`. A capacity reduction must still cover all enrollments in the class.

`POST /api/v1/courses` request body:

```json
{
  "course_code": "IT3011",
  "title": "Introduction to Databases",
  "description": "Fundamentals of relational databases",
  "credits": 3,
  "department_id": 1,
  "status": "Active"
}
```

## Known issues

- **Seeded registration progress.** Every seeded course and class request is `Locked` and each class request has one enrollment. The seed has no draft requests and only one class per offering. Student 14, the only Student without requests, is `Suspended`. For a registration demo, create a new Student and a second class in the same offering.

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
| `SECRET_KEY` | `change-me-in-production` | JWT signing key |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token TTL |

## License

MIT
