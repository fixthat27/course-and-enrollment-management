# Identity module

## Scope and decisions

Implements FR-01/02: login, current account, Manager account/profile management.
Uses the current approved DDL without schema changes, per the team's decision on
2026-11-28: Students.id, Lecturers.id and Managers.id reference Users.id;
Student profile has its own status. These DDL decisions take precedence over
schema differences in specification 1.2.

## Workflow implementation

1. `schemas.py`: DTOs for login, create/update account and role profile, filters,
   paginated results. Reject extra fields, invalid roles, null required fields,
   profile fields belonging to another role. PATCH distinguishes omitted/null.
2. `repository.py`: parameterized T-SQL email lookup, account/profile/department
   lookup, filtered search by name/email/profile code, role/status/department,
   COUNT plus stable OFFSET/FETCH pagination. All resources close on failure.
   Account/profile writes share one transaction and roll back together.
3. `service.py`: credential/status checks, date boundaries matching DDL,
   profile/role checks, duplicate and constraint error translation.
4. `router.py`, `dependencies.py`: active-account authentication, Manager RBAC,
   response validation, identity error envelope. No SQL in routes.
5. `__init__.py`, `app/api.py`: export/register identity once; existing main.py
   already includes the central API router.
6. `tests/unit/test_identity*.py`: service, API, schema, resource cleanup and
   rollback tests. Mock tests do not establish SQL Server transaction behavior.

## API

All paths below start with `/api/v1`.

| Method | Path | Access | Result |
| --- | --- | --- | --- |
| POST | /auth/login | Public | access_token, token_type, user |
| GET | /auth/me | Active account | Own user and profile, including department name |
| GET | /manager/users | Manager | items, total, limit, offset |
| GET | /manager/users/{id} | Manager | User and matching role profile |
| POST | /manager/users | Manager | 201 user and profile |
| PATCH | /manager/users/{id} | Manager | Updated user and profile |

List filters: role, status, department_id, q (literal substring of name/email/code),
limit (default 20, maximum 100), offset (default 0). Items include profile_code
and department_id. Count and page use separate SELECT statements; concurrent
writes can change the total between those statements.

Legacy `/users` GET/POST/PATCH routes remain available but now require Manager
access. Their list retains the array response, with bounded pagination.
Creation now requires `profile` to avoid orphan accounts. Login adds `user`.
These changes require clients to send bearer credentials and profile data.

Create example:

```json
{
  "email": "student@example.com", "password": "ExamplePassword123",
  "full_name": "Demo Student", "role": "Student",
  "profile": {"student_code": "DEMO001", "department_id": 1, "admission_year": 2026}
}
```

Profile keys: Student = student_code, department_id, admission_year, status;
Lecturer = lecturer_code, department_id; Manager = manager_code.
Only the matching code is required on creation. Student status defaults to
Undergraduate in SQL Server. Account status defaults to Active.
PATCH accepts full_name, dob, gender, status and profile; cannot change role,
email or password. Null dob/gender/department/admission_year clears that field.

Errors use `{"error":{"code":"...","message":"...","details":{}}}`:
401 INVALID_CREDENTIALS, 403 ACCOUNT_SUSPENDED/FORBIDDEN,
404 USER_NOT_FOUND, 409 DUPLICATE_EMAIL/DUPLICATE_CODE/INVALID_INPUT,
422 INVALID_INPUT. No password hashes in responses or raw SQL errors.

## Local verification

```powershell
cd backend
.venv/Scripts/python -m pytest tests -q -p no:cacheprovider
.venv/Scripts/python -m uvicorn app.main:app --reload
```

Open `/docs`; authenticate with a valid Active Manager, authorize with the bearer
token, try user filters, a create with a matching profile, PATCH with null dob,
and a Student token on Manager routes (403). Creating test accounts should use
a dedicated test database. Do not run destructive tests on the team's database.

Seed hashes in `05_data.sql` are bcrypt, while the currently approved password
helper uses Argon2 only. Seed login cannot be used to validate successful login;
use a Manager with a valid Argon2 hash. No new hashing dependency or seed changes
are included. Unknown hashes return a controlled 401. Supporting bcrypt requires
a separate dependency decision.
