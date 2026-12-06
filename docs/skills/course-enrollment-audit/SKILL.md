---
name: course-enrollment-audit
description: Audit the Course & Enrollment Management repository against its 1.2 specification, ERD, SQL Server DDL, and running FastAPI contract. Use for module-boundary reviews, shared-code refactor proposals, requirement coverage assessments, and milestone planning.
---

# Audit Course & Enrollment Management

Work from the project root and apply `AGENTS.md`. For an audit, deliver findings and a proposed plan for review. Apply implementation changes only within the authorized scope. Use Vietnamese for team-facing reports and preserve English code and API identifiers.

## 1. Map structure and trace requests

- Record the branch, commit and working-tree changes. Inventory tracked files and nested agent instructions. Inspect `README.md`, `docs/QUERY_DEVELOPMENT_WORKFLOW.md`, `docs/IDENTITY_MODULE.md` and `backend/requirements.txt`.
- Start at `backend/app/main.py` and `backend/app/api.py`. Verify that imports and router registration work before treating a decorator as a live route. Trace HTTP → Pydantic and auth dependencies → service → parameterized repository SQL → SQL Server → response schema. Check error handling around dependency resolution as well as inside route handlers.
- The four module boundaries in `backend/app/modules/` are:
  - `identity` owns login, current account, Manager account/profile operations and shared bearer/role dependencies. `core/security.py` supplies JWT and password helpers.
  - `courses` owns catalog, term, offering, class, participation and lecturer-assignment operations. Some operations currently exist only in service/repository code. Current write repositories contain transactional invariant checks.
  - `registration` owns Student course/class requests and the atomic enrollment write on class lock. It rechecks the account/profile inside the transaction and passes the existing cursor to repository functions.
  - `student_enrollments` owns scoped reads of official enrollments and existing grades. Ownership and lecturer assignment constrain reads. Treat grade write and completion as separate use cases requiring their own contract coverage.
- `app/database/connection.py` supplies SQL Server connections via pyodbc. `app/database/transaction.py` commits/rolls back and closes the connection. `app/core/exceptions.py` defines `AppError`; inspect the module adapters for the actual HTTP policy. SQL setup lives in `database/script/01_database.sql` through `05_data.sql`. Tests live in `backend/tests/{unit,integration}` and `database/tests`.

## 2. Check specification and runtime alignment

- Read `docs/Course_Enrollment_Management_1.2.md`, especially FR-01–13, BR-01–20, §3.3–§7 and §9. Compare it with `design/Relational database.png`, checked-in DDL, constraints/indexes, seed, recorded team decisions, DTOs, actual OpenAPI and tests. Record conflicts with file/line, effect and decision owner. Check whether a decision applies to the exact scope of the conflict.
- Verify these known drift points on every applicable audit. The ERD/1.2 uses profile `user_id`, singular `LecturerCourseParticipations` and independent one-to-one request keys. Checked-in DDL uses profile `id`, `LecturersCourseParticipations`, redundant request keys and different UNIQUE constraints, nullability and status domains. `docs/IDENTITY_MODULE.md` records a scoped identity DDL decision. Keep proposed semantics explicit and resolve schema/API/business conflicts through the approvals in `AGENTS.md`.
- Trace enrollments through class request → course request → Student → User and class request → class → offering → course/term. Check whether the two branches refer to the same offering and whether redundant keys agree in the current DDL. Read the confirmation time from the class request lock timestamp. Check NULLs, one-to-many join multiplication, stable sorting and empty classes. Use SQL for aggregates.
- For writes, verify object ownership, the allowed state transition, the matching offering, rollback and idempotency. Check that capacity edits and registration serialize on the same class row before reading occupancy. Record lock order, same-connection scope and retry behavior across both modules. Require two independent SQL Server connections to claim last-seat concurrency coverage. Keep schedule overlap, `Dropped` seat treatment, and letter-grade policy tied to recorded decisions.

## 3. Propose small, compatible extractions

- Compare callers before extracting. Reuse `app/database/rows.py` for dict mapping, `get_connection()` for connections and `transaction()` for existing command boundaries. Preserve connection and cursor ownership, lock hints, rollback boundaries, and parameter binding. Keep SQL identifier interpolation limited to code-owned allowlists.
- Use `identity.dependencies.get_current_user` for bearer identity and inspect `require_roles` for route-level role checks. Keep object scoping and transactional rechecks with the owning domain. Reuse `app/core/http_errors.py` for existing error envelopes and `app/database/errors.py` for shared SQL Server constraint classification. Preserve each route's status, error code, body and authentication headers through its HTTP adapter.
- Compare pagination shapes, search semantics, PATCH omission versus explicit null, and legacy aliases before moving helpers. Extract common occupancy facts through the existing cursor only after the counting policy is approved. Keep capacity, assignment and grade policies visibly owned by their modules. Avoid generic CRUD base classes and cross-module repository dependencies that hide domain locks or checks.

## 4. Verify progress and define the next milestone

- Run the repository's documented test command with its configured interpreter. Check application import, OpenAPI, response contracts and negative authorization cases. Use an isolated SQL Server fixture for DDL, seed and T-SQL. The courses integration suite uses `COURSE_SQL_TESTS=1` with transactional DDL in local `tempdb`. Verify the target before running it and report skips and limitations. Report diagnostics with temporary changes separately from the checkout baseline.
- Deliver an architecture map; findings ordered by correctness, integrity, authorization, contract and maintainability; coverage by FR and relevant BR/Q/T IDs; a refactoring sequence with preserved behavior and verification per step; and one milestone with prerequisites and acceptance checks. Distinguish implemented code, observed runtime behavior, missing work and decisions awaiting approval.
- Check the final diff against the requested scope. For the baseline audit at `cce1f5e`, see [Codebase audit](../../CODEBASE_AUDIT.md). Revalidate its findings against the current commit.
