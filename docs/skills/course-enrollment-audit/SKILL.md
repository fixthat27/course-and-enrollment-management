---
name: course-enrollment-audit
description: Audit the Course & Enrollment Management repository against its 1.2 specification, ERD, SQL Server DDL, and running FastAPI contract. Use for module-boundary reviews, backend feature generation and modular refactors, requirement coverage assessments, and milestone planning.
---

# Audit Course & Enrollment Management

Work from the project root and apply `AGENTS.md`. For an audit, deliver findings and a proposed plan for review. Apply implementation changes only within the authorized scope. Use Vietnamese for team-facing reports and preserve English code and API identifiers.

## 1. Map structure and trace requests

- Record the branch, commit and working-tree changes. Inventory tracked files and nested agent instructions. Inspect `README.md`, `docs/QUERY_DEVELOPMENT_WORKFLOW.md`, `docs/IDENTITY_MODULE.md` and `backend/requirements.txt`.
- Start at `backend/app/main.py` and `backend/app/api.py`. Verify that imports and router registration work before treating a decorator as a live route. Trace HTTP → Pydantic and auth dependencies → service → parameterized repository SQL → SQL Server → response schema. Check error handling around dependency resolution as well as inside route handlers.
- SQL Server setup lives in `database/script/01_database.sql` through `09_reports_analytics.sql`. Tests live in `backend/tests/{unit,integration}` and `database/tests`.

### Backend layout for implementation and review

```text
backend/app/
├── api.py
├── main.py
├── shared/
│   ├── database/              # connection, transaction, row mapping, constraint diagnostics
│   ├── config.py
│   ├── http.py
│   ├── http_errors.py
│   ├── exceptions.py
│   ├── validations.py
│   ├── utils.py
│   ├── repository.py          # parameterized reads and allowlisted write helpers
│   ├── schemas.py
│   └── types.py
└── modules/
    ├── identity/
    │   ├── auth/              # login, bearer tokens and role dependencies
    │   └── manage_user/       # accounts, role profiles and Manager/legacy reads
    ├── courses/
    │   ├── catalog/
    │   ├── offerings/
    │   ├── class/             # schedule, capacity and lecturer assignment
    │   └── participation/     # lecturer–course relationship
    ├── facility/
    │   ├── department/        # authenticated directory and Manager CRUD
    │   └── term/
    ├── registration/
    │   ├── course/
    │   ├── class/
    │   └── confirmation/      # both phase locks and the atomic enrollment write
    ├── reports/               # Manager demand, capacity, workload, enrollments and grade statistics
    └── enrollment/            # scoped reads of official enrollments and grades
```

Before moving code, map each source file and symbol to its destination. Keep package names in snake_case. Register each feature router in `app/api.py`, preserving the static route priority over overlapping dynamic paths. Inside a package named `class`, use relative imports. When importing that package from the registry, use `import_module` with the full module path.

| File | Responsibility |
| --- | --- |
| `router.py` | Declare endpoints, bind parameters and auth dependencies, call the service and return the response. Put transport-specific error translation in the HTTP adapter. |
| `service.py` | Coordinate use cases, transactions and repository calls. Evaluate domain rules using validations and raise domain exceptions. Keep SQL in repositories. |
| `repository.py` | Execute parameterized SQL and return rows, counts or write results. Pass the same cursor through operations requiring the same lock. Keep domain decisions, service calls and HTTP exceptions out of the data layer. |
| `schemas.py` | Define Pydantic input/output DTOs, declarative field constraints and validator bindings. Put the validation functions in `validations.py`. |
| `exceptions.py` and `validations.py` | Own domain errors and reusable validity checks respectively. Keep helpers specific to one domain at `app/modules/<domain>/`, alongside its feature packages. |
| `utils.py` and infrastructure | Place a helper, base type, exception or validation in `app/shared/` when it serves two or more domains or supplies common infrastructure. Compare contracts before consolidating similar helpers. |

Every repository module, class, method and query function needs a docstring. For each callable, document the query purpose, each argument under `Args`, and its result under `Returns`. Specify optional filters, ordering, missing rows and transaction/lock requirements where relevant.

In every `schemas.py`, put one short purpose docstring immediately below each schema or enum class declaration. Identify its use, such as a create request, API response or list filter. Omit module docstrings, inline comments and comments above fields or enum values. When editing documentation, preserve annotations, defaults, validator bindings and all `Field(...)` arguments, including existing descriptions.

## 2. Check specification and runtime alignment

- Read `docs/Course_Enrollment_Management_1.2.md`, especially FR-01–13, BR-01–20, §3.3–§7 and §9. Compare it with `design/Relational database.png`, checked-in DDL, constraints/indexes, seed, recorded team decisions, DTOs, actual OpenAPI and tests. Record conflicts with file/line, effect and decision owner. Check whether a decision applies to the exact scope of the conflict.
- The team keeps the checked-in DDL as the physical schema (specification §1.5, which lists every difference from the ERD). Use DDL names: profile `id`, `LecturersCourseParticipations`, redundant request keys `StudentClassRequests.student_id` and `StudentEnrollments.course_request_id`. Because the DDL lacks single-column UNIQUE on `StudentClassRequests.course_request_id` and `StudentEnrollments.class_request_id`, verify that services enforce one child per parent under locks. Every enrollment status occupies a seat, including `Dropped` (BR-15). Keep proposed semantics explicit, such as transitions to `Studying`/`Dropped` and offering `Ongoing`/`Close`. Resolve schema/API/business conflicts through the approvals in `AGENTS.md`.
- Trace enrollments through class request → course request → Student → User and class request → class → offering → course/term. Check whether the two branches refer to the same offering and whether redundant keys agree in the current DDL. Read the confirmation time from the class request lock timestamp. Check NULLs, one-to-many join multiplication, stable sorting and empty classes. Use SQL for aggregates.
- For writes, verify object ownership, the allowed state transition, the matching offering, rollback and idempotency. Check that capacity edits and registration serialize on the same class row before reading occupancy. Record lock order, same-connection scope and retry behavior across both modules. Require two independent SQL Server connections to claim last-seat concurrency coverage. Keep schedule overlap and letter-grade policy tied to recorded decisions.

### Integration checks for the December 2026 decisions

- Read docs/INTEGRATION_HANDOFF.md. Separate delivered endpoints from contracts owned by Thịnh, Trí and Khánh. Do not implement another owner's procedures or register unavailable routers. Preserve legacy lecturer write payloads. Check that exact lecturer-name catalog filtering is absent.
- Validate the one-current-term filtered index, both independent UTC windows, null pairing, the exclusive end boundary and Vietnam time conversion. Check automatic confirmation at each deadline, startup catch-up, class priority by selected_at then id, and unconfirmed drafts when full. Check schedule conflicts at selection, replacement and confirmation. Verify Student write enforcement separately from disabled buttons. Include Selected and Locked in the 25-credit limit under the Student lock.
- Require both course weights without SQL defaults. Verify that service and set-based trigger reject weight changes immediately after creation, even without grades. Only unreferenced courses may be deleted and recreated. Grade writes must reread after the trigger and precede completion. Direct OUTPUT without INTO is incompatible with an enabled trigger on the same DML event.
- Use 02–09 in an isolated empty courses fixture. Test the existing-database upgrade separately with a complete and incomplete mapping. Never replay demo data on populated databases. Check Q25, empty classes, all occupancy statuses, nulls, tied modes, rank ties, previous offerings and role visibility. Historical data uses is_current=0 independently of window expiry.

## 3. Propose small, compatible extractions

- Compare callers before extracting. Reuse `app/shared/database/rows.py` for dict mapping, `get_connection()` for connections and `transaction()` for existing command boundaries. Preserve connection and cursor ownership, lock hints, rollback boundaries, and parameter binding. Keep SQL identifier interpolation limited to code-owned allowlists.
- Use `identity.auth.dependencies.get_current_user` for bearer identity and inspect `require_roles` for route-level role checks. Keep object scoping and transactional rechecks with the owning domain. Reuse `app/shared/http_errors.py` for existing error envelopes and `app/shared/database/errors.py` for shared SQL Server constraint classification. Preserve each route's status, error code, body and authentication headers through its HTTP adapter.
- Compare pagination shapes, search semantics, PATCH omission versus explicit null, and legacy aliases before moving helpers. Extract common occupancy facts through the existing cursor only after the counting policy is approved. Keep capacity, assignment and grade policies visibly owned by their modules. Avoid generic CRUD base classes and cross-module repository dependencies that hide domain locks or checks.

## 4. Verify progress and define the next milestone

- Run the repository's documented test command with its configured interpreter. Check application import, OpenAPI, response contracts and negative authorization cases. Use an isolated SQL Server fixture for DDL, seed and T-SQL. The courses integration suite uses `COURSE_SQL_TESTS=1` with transactional DDL in an empty, dedicated local `CEM_Courses_Test` database. Verify the target before running it and report skips and limitations. Report diagnostics with temporary changes separately from the checkout baseline.
- Deliver an architecture map; findings ordered by correctness, integrity, authorization, contract and maintainability; coverage by FR and relevant BR/Q/T IDs; a refactoring sequence with preserved behavior and verification per step; and one milestone with prerequisites and acceptance checks. Distinguish implemented code, observed runtime behavior, missing work and decisions awaiting approval.
- Check the final diff against the requested scope. Revalidate historical findings against the current commit.
