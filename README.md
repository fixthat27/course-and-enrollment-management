# Course & Enrollment Management

FastAPI backend for managing courses and user enrollment with SQL Server persistence.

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
```

The [backend skill](docs/skills/course-enrollment-audit/SKILL.md) describes layer responsibilities and documentation standards. The [refactor map](docs/BACKEND_REFACTOR_MAP.md) lists the old and new locations of backend symbols.

## Setup

### 1. Database

For a fresh local database, run the following in one SQLCMD session from the repository root. The first script selects the database for the remaining scripts.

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

### Tests

From `backend/`, run `.\.venv\Scripts\python -m pytest tests/unit -q` for unit tests. To include the SQL Server integration tests, run the following in a separate PowerShell session from `backend/`. The fixture creates tables in the local instance's `tempdb` and rolls back after each test.

```powershell
$env:DB_SERVER = '.\SQLEXPRESS'
$env:DB_NAME = 'tempdb'
$env:DB_WINDOWS_AUTH = 'true'
$env:COURSE_SQL_TESTS = '1'
.\.venv\Scripts\python -m pytest tests -q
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

POST an offering with `{"course_id": 1, "term_id": 2}`. Status defaults to `Open`. PATCH accepts any supplied subset of `course_id`, `term_id` and `status`. List, detail, POST and PATCH return the same fields per offering: `id`, `course_code`, `course_name`, `description`, `credits`, `department_name`, `course_status`, `term`, `status` and `class_count`. The `term` field combines the academic year and semester. The count includes closed classes and is zero for an empty offering.

`GET /api/v1/courses?lecturer_name=Nguyễn%20Văn%20An` returns courses linked through participation to lecturers with that full name. Courses appear even if the lecturer has no assigned class. Course writes accept `department_id` and the course response displays `department_name`.

To register several courses for one lecturer, POST their full name in `lecturer` and two parallel arrays, `course_id` (string IDs) and `course_name` (matching catalog titles). Each pair creates one row in `dbo.LecturersCourseParticipations`. The command requires one identifiable active lecturer and rolls back the entire batch on a conflict. The response lists the submitted courses in order and returns the first pair's ID. GET, PATCH and DELETE by participation ID each address one pair. A class assignment protects its lecturer-course pair from replacement or deletion.

Class requests use `course_offering_id`, a lecturer name, an English weekday and `HH:mm` times. The module resolves the lecturer to an eligible account and stores `offering_id`, `lecturer_id` and a weekday from 1 (Monday) to 7 (Sunday). API class statuses `Active` and `Inactive` correspond to SQL `Open` and `Closed`. Other stored class statuses are returned as stored. Capacity reductions are allowed when the new capacity covers all linked enrollment rows. Smaller reductions need a team decision on which enrollment statuses occupy seats.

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

- **Course management permissions.** Write routes under `/api/v1/courses` currently lack authentication and a Manager role check. Restrict access to these routes before exposing the application to untrusted clients.
- **Seeded registration progress.** Students 12, 13 and 15 have class requests whose parent course requests (6, 7 and 8) are still `Selected`. Reading their registration progress returns HTTP 500 with `DATA_INTEGRITY_ERROR`. For a registration demo, use a new Student and lock the course request before selecting a class.
- **Offering contract.** Section 6.9 of the 1.2 specification also lists `course_id`, `department_id`, `term_id`, `academic_year` and `semester` as response fields. The running API exposes the fields documented above. Use `/openapi.json` for the current response schema.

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
