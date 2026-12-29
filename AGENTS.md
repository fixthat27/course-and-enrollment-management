# AGENTS.md

## Scope and priorities

These instructions apply throughout this repository. Follow more specific instructions in a nested AGENTS.md for its subtree. Explicit user instructions take precedence. Prioritize data integrity, authorization, contract compatibility and testability before UI polish.

- Start with `git status -sb` and inspect the relevant diff. Preserve local work. If a change directly conflicts with someone else's edits, pause that part and explain the conflict.
- Read [the specification](docs/Course_Enrollment_Management_1.2.md), [setup and tests](README.md) and the affected implementation before editing. For multi-step tasks, outline files, database and API impact, and verification.
- Use the current SQL scripts for physical schema details, even when the ERD differs. Check FastAPI's generated OpenAPI for registered routes. Report discrepancies with paths and consequences. Ask before implementing an unresolved policy or changing a requirement.
- Use English for code, identifiers and documentation. Communicate with the team in Vietnamese unless asked otherwise. For reviews, lead with correctness, security and concurrency findings and do not edit files unless asked.

## Setup and commands

Use PowerShell from the repository root. Reuse the existing virtual environment. For first-time setup, follow [README setup](README.md#setup) for SQL Server, the ODBC driver and a private `.env`.

```powershell
# First-time Python setup
cd backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt

# Local server, with the registration worker enabled
.\.venv\Scripts\python -m uvicorn app.main:app --reload

# Run these separately from backend/
.\.venv\Scripts\python -m pytest tests/unit -q
.\.venv\Scripts\python -c "from app.main import app; print(*app.openapi()['paths'], sep='\n')"
```

From the repository root run `node --test backend/tests/frontend/*.test.mjs` and `git diff --check`. Swagger is at `/docs`, the portal at `/ui/` and the connectivity check at `/health`. Starting the server can confirm expired requests on its configured database.

## Repository conventions

- `backend/app/api.py` registers feature routers under `/api/v1`. Keep static paths such as `/courses/offerings` before parameterized routes. Follow the [feature workflow](docs/QUERY_DEVELOPMENT_WORKFLOW.md).
- Keep FastAPI handlers thin. Validate DTOs with Pydantic, own business rules and transaction boundaries in services, and put parameterized T-SQL in pyodbc repositories. Reuse `backend/app/shared/` for common infrastructure.
- `frontend/` uses HTML, CSS, JavaScript and local Bootstrap. Keep requests, form conversions, views and controllers separate. Display business labels and real API errors. Avoid exposing internal IDs as user inputs.
- Respect module ownership. Tân covers schema, registry, catalog, facility, reports, portal and docs. Thịnh covers identity, directory, RBAC and SMTP. Trí covers course registration, schedules and history. Khánh covers class registration, enrollment and grading. Limit work to the assigned scope.
- Keep changes small. Avoid unrelated refactors, formatting churn, speculative abstractions and new frameworks.

## Database and API guardrails

- Fresh isolated demos use `database/script/01_database.sql` through `10_security_roles.sql` once in order. Never replay the seed on an existing database. For older schemas require an approved upgrade plan, a verified backup, explicit per-course weights and the chosen current term. Preserve historical scores.
- Follow BR-01 through BR-20. Use profile `id` as the Users key and `LecturersCourseParticipations` for eligibility. Check redundant request keys, offering consistency and one child per parent under locks. Never silently repair inconsistent records.
- Keep both registration windows independent and use UTC with an exclusive end. Enforce 25 credits under the Student lock. Confirmation locks the Student before the class, rechecks eligibility, conflicts and capacity, and atomically locks the request and creates one Verified enrollment. Preserve idempotency, rollback and bounded retries. Every enrollment occupies a seat.
- Keep weights immutable and null scores distinct from zero. Only the assigned lecturer can save grades. Use `OUTPUT ... INTO` for writes affected by triggers and reread derived results before completion.
- Authenticate and authorize each object on the server. Keep secrets, hashes, SQL diagnostics and tokens out of logs and unauthorized responses. Preserve status codes, error envelopes, pagination, legacy fields and omitted versus null PATCH fields. Do not bypass auth for tests.
- Use SQL for reporting. Check empty groups, nulls and join cardinality. Never mask duplicate rows with an unexplained DISTINCT.

## Approval boundaries

Obtain explicit approval before the following actions unless the user has already authorized that exact action.

- Change schema, constraints, indexes, migrations, deployed data, business rules, permissions, grade policy or breaking API contracts.
- Add dependencies, change architecture or restructure unrelated modules.
- Run destructive SQL, reset a database, modify a shared environment, deploy remotely or access secrets beyond the task.
- Commit, push, merge, rebase, hard-reset or delete branches. Use Conventional Commits when asked to commit.

## Verification and handoff

- Reproduce bugs or state the expected failing case first. Add relevant boundary, authorization, ownership and rollback tests. Preserve regression coverage.
- Follow [SQL test setup](README.md#tests). Enable one suite at a time. `COURSE_SQL_TESTS=1` requires an empty local `CEM_Courses_Test` and rolls back. `REGISTRATION_SQL_TESTS=1` commits to a disposable local `CEM_Registration_Test`. Use `catalog_fixture.sql` instead of the demo seed. Never run the worker against the registration fixture.
- Use real SQL Server for DDL, locking and concurrency. Check last-seat contention with two independent connections, repeated locks, rollback and competing capacity edits. Mocks cannot validate SQL Server locking.
- Review the diff, check for secrets and update affected documentation. Report status, changes, relevant requirement IDs, database or API impact, actual test results and remaining limitations. Never report skipped tests as passed.
