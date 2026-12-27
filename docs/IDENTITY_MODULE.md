# Identity module

## Scope and decisions

Implements FR-01/02: login, current account, Manager account/profile management.
Uses the current approved DDL without schema changes, per the team's decision on
2026-11-28: Students.id, Lecturers.id and Managers.id reference Users.id;
Student profile has its own status. These DDL decisions take precedence over
schema differences in specification 1.2.

## Workflow implementation

1. `auth/schemas.py` and `manage_user/schemas.py` define login, account, profile and search DTOs. `identity/validations.py` checks role-specific fields, dates and PATCH semantics.
2. `manage_user/repository.py` executes parameterized account/profile queries and stable ID-ordered pagination. The account service passes its transaction cursor through both account and profile writes.
3. `auth/service.py` verifies credentials, signs login tokens and resolves active accounts. `manage_user/service.py` handles Manager use cases and translates constraint errors.
4. `auth/dependencies.py` resolves bearer identity and role requirements. Both routers use the identity HTTP error adapter.
5. `app/api.py` registers the auth, Manager and legacy user routers under `/api/v1`.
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
Account and profile creation share one transaction. The profile object is required for Lecturer creation and optional for Student and Manager creation.

Create example:

```json
{
  "personal_email": "student@example.org",
  "full_name": "Demo Student", "role": "Student",
  "profile": {"department_id": 1, "admission_year": 2026}
}
```

Profile keys: Student = student_code, department_id, admission_year, status;
Lecturer = lecturer_code, department_id; Manager = manager_code.
Student creation assigns the student code, login email and password automatically. The personal email receives the credentials after commit. Lecturer creation requires personal_email and profile.department_id and issues credentials using the department email prefix. Manager creation still requires email and password. Student status defaults to
Undergraduate in SQL Server. Account status defaults to Active.
PATCH accepts full_name, dob, gender, status and profile; cannot change role,
email or password. Null dob/gender/department/admission_year clears that field.
Both PATCH routes reject the entire request with `422 INVALID_INPUT` if the
profile includes `student_code` or `lecturer_code`, even when unchanged or null.
These codes remain visible in responses. Manager codes remain editable.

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

Seed hashes in `05_data.sql` use Argon2id and the documented demo password
`123456`, compatible with the current password helper.
