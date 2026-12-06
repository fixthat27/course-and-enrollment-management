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

```
course-and-enrollment-management/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI application
│   │   ├── api.py                  # Unified API router registry (/api/v1)
│   │   ├── core/                   # Shared infrastructure & utilities
│   │   │   ├── config.py           # Environment-based settings
│   │   │   ├── security.py         # Password hashing & JWT helpers
│   │   │   └── exceptions.py       # Custom application exceptions
│   │   ├── database/
│   │   │   ├── connection.py       # pyodbc connection factory
│   │   │   └── transaction.py      # transaction context manager
│   │   ├── modules/                # Business-based domain modules
│   │   │   ├── identity/           # Users & Authentication domain
│   │   │   │   ├── dependencies.py # Auth & RBAC dependencies
│   │   │   │   ├── repository.py   # DB queries for Users table
│   │   │   │   ├── router.py       # /auth and /users endpoints
│   │   │   │   ├── schemas.py      # User & Auth Pydantic models
│   │   │   │   └── service.py      # Auth & User business logic
│   │   │   └── courses/            # Course management domain
│   │   │       ├── repository.py   # DB queries for Courses table
│   │   │       ├── router.py       # /courses endpoints
│   │   │       ├── schemas.py      # Course Pydantic models
│   │   │       └── service.py      # Course business logic & validation
│   │   ├── repositories/           # Backward-compatibility layer
│   │   ├── routers/                # Backward-compatibility layer
│   │   ├── schemas/                # Backward-compatibility layer
│   │   └── services/               # Backward-compatibility layer
│   ├── requirements.txt            # Python dependencies
│   └── .env.example                # Environment variable template
├── database/
│   ├── 01_database.sql             # CREATE DATABASE
│   ├── 02_tables.sql               # Tables definition
│   ├── 03_constraints.sql          # Constraints definition
│   └── 05_data.sql                 # Seed data
└── README.md
```

## Setup

### 1. Database

Run the SQL scripts in order against a SQL Server instance:

```sql
:r database/01_database.sql
:r database/02_tables.sql
:r database/05_data.sql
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

Response:

```json
{
  "access_token": "<jwt>",
  "token_type": "bearer"
}
```

### Users

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/users` | List all users |
| GET | `/api/v1/users/{user_id}` | Get a user by ID |
| POST | `/api/v1/users` | Create a new user |
| PATCH | `/api/v1/users/{user_id}` | Partially update a user |

`POST /api/v1/users` request body:

```json
{
  "email": "new@edu.vn",
  "password": "Str0ng!Pass",
  "full_name": "New User",
  "role": "Student",
  "status": "Active"
}
```

### Courses

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/courses` | List courses in ID order. Combine optional `q` (literal code/title substring), `department_id`, and `lecturer_id` filters. |
| GET | `/api/v1/courses/{course_id}` | Get a course by ID |
| POST | `/api/v1/courses` | Create a new course |
| PATCH | `/api/v1/courses/{course_id}` | Partially update a course |
| DELETE | `/api/v1/courses/{course_id}` | Delete a course |

The courses router also serves the following resources under `/api/v1/courses`.

| Resource | Collection | By ID |
| --- | --- | --- |
| `/offerings` | POST | GET, PATCH, DELETE |
| `/classes` | POST | GET, PATCH, DELETE |
| `/lecturer-participations` | POST | GET, PATCH, DELETE |
| `/terms` | | GET |

`GET /api/v1/courses?lecturer_id=4` returns every course linked to lecturer 4 through participation, across terms and including courses with no class assigned to that lecturer. The response is the existing JSON array of courses.

To register several courses for one lecturer, POST their full name in `lecturer` and two parallel arrays, `course_id` (string IDs) and `course_name` (matching catalog titles). Each pair creates one row in `dbo.LecturersCourseParticipations`. The command requires one identifiable active lecturer and rolls back the entire batch on a conflict. The response lists the submitted courses in order and returns the first pair's ID. GET, PATCH and DELETE by participation ID each address one pair. A class assignment protects its lecturer-course pair from replacement or deletion.

Class requests use `course_offering_id`, a lecturer name, an English weekday and `HH:mm` times. The module resolves the lecturer to an eligible account and stores `offering_id`, `lecturer_id` and a weekday from 1 (Monday) to 7 (Sunday). API class statuses `Active` and `Inactive` correspond to SQL `Open` and `Closed`. Other stored class statuses are returned as stored. Capacity reductions are allowed when the new capacity covers all linked enrollment rows. Smaller reductions need a team decision on which enrollment statuses occupy seats.

These endpoints follow the checked-in SQL Server DDL and existing HTTP payloads. Course-route authentication and Manager authorization are pending a separate change.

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
