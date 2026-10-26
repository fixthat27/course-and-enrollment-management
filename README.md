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
│   │   ├── main.py                 # FastAPI app + router registration
│   │   ├── core/
│   │   │   ├── config.py           # Environment-based settings
│   │   │   ├── security.py         # Password hashing & JWT helpers
│   │   │   └── exceptions.py       # Custom application exceptions
│   │   ├── database/
│   │   │   ├── connection.py       # pyodbc connection factory
│   │   │   └── transaction.py      # transaction context manager
│   │   ├── repositories/
│   │   │   └── user_repository.py  # DB queries for Users table
│   │   ├── routers/
│   │   │   ├── auth.py             # /auth routes (login)
│   │   │   └── user.py             # /users routes (CRUD)
│   │   ├── schemas/
│   │   │   ├── auth.py             # LoginRequest, Token, TokenData
│   │   │   └── user.py             # UserCreate, UserUpdate, UserResponse
│   │   └── services/
│   │       ├── auth_service.py     # authenticate_user, get_current_user
│   │       └── user_service.py     # list/find/create/update users
│   ├── requirements.txt            # Python dependencies
│   └── .env.example                # Environment variable template
├── database/
│   ├── 01_database.sql             # CREATE DATABASE
│   ├── 02_tables.sql               # CREATE TABLE dbo.Users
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
