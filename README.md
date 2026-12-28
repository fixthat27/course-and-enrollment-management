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

## Overview

A student may want a course before knowing which class fits their timetable. Counting every tentative choice as a seat would distort capacity reports. This academic portal keeps course demand, class choices and confirmed enrollments separate, so staff can trace a grade back to the student, class and term.

**Submission baseline** [9e70511](https://github.com/fixthat27/course-and-enrollment-management/tree/9e705113d37cb0e9d548b5016a831f780389dbde) on main. Use that source tree for the demo. Older feature branches may lack SQL objects or portal updates.

- **Students** browse offerings, select courses up to 25 credits per term, choose classes after course confirmation and review their schedule and past results.
- **Lecturers** open assigned classes, review rosters, save component scores and complete eligible enrollments.
- **Managers** manage users, terms, registration windows, departments, courses, offerings, teaching assignments and capacity. Six reports summarize demand, seats, enrollments, workload and exam results.

[ERD overview](presentation/final/overview.svg) · [Full ERD](presentation/final/erd.svg) · [Relational schema](presentation/final/schema.md) · [Demo checklist](presentation/final/demo.md) · [SRS 1.2](docs/Course_Enrollment_Management_1.2.md) · [Integration handoff](docs/INTEGRATION_HANDOFF.md)

## Architecture

FastAPI serves the HTML, CSS, JavaScript and local Bootstrap portal at `/ui/`. It sends JSON to `/api/v1`. Pydantic validates requests. Routers pass work to services that check role and ownership and coordinate transactions. Repositories use parameterized pyodbc calls over encrypted ODBC connections to Microsoft SQL Server.

Login verifies an Argon2 password hash with pwdlib. The portal stores a python-jose JWT in tab session storage and sends it as a Bearer token. The application checks the current user on reload. Database permissions apply to the backend connection separately.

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
frontend/                 # Role-based portal and local Bootstrap CSS
```

## Local setup

Run commands from the repository root unless indicated. Use Python 3.11+ with pip and venv, Microsoft ODBC Driver 18 for SQL Server, SQL Server 2017+ (compatibility level at least 110), and the ODBC version of sqlcmd. For the demo, use a separate SQL instance or an empty disposable database.

- **Windows** Install SQL Server Developer or Express, Driver 18 and SQL command-line utilities. For a local Express instance use `localhost\SQLEXPRESS` and Windows authentication. Check `Get-OdbcDriver -Name 'ODBC Driver 18 for SQL Server'`.
- **macOS** Use a reachable SQL Server or an appropriate Docker host. Install Homebrew and the Microsoft tools below. Check that Python and the driver use matching architectures.

```bash
brew tap microsoft/mssql-release https://github.com/Microsoft/homebrew-mssql-release
brew update
HOMEBREW_ACCEPT_EULA=Y brew install unixodbc msodbcsql18 mssql-tools18
odbcinst -q -d
```

For an optional local SQL Server 2022 container, start Docker and set a strong private `MSSQL_SA_PASSWORD` in the shell environment. Run this once after accepting the image license. The image targets x86-64. Apple Silicon requires emulation, so verify startup in advance or use a separate SQL Server host.

```sh
docker run --name cem-demo -e ACCEPT_EULA=Y -e MSSQL_SA_PASSWORD -p 127.0.0.1:15431:1433 -d --platform linux/amd64 mcr.microsoft.com/mssql/server:2022-latest
docker logs cem-demo
```

Wait for SQL Server to accept connections. Reuse the same container with `docker start cem-demo`. Removing it loses its data unless you provision persistent storage.

### 1. Fresh demo database only

Check that `CourseEnrollmentManagement` does **not** exist on the target. Script 01 selects an existing database if one is present. Never seed a shared or populated database. Save the block below as a temporary `init-demo.sql` in the root. Run one command there, using a setup account. The `-I` option enables quoted identifiers and `-b` stops on SQL errors. The local container command prompts for the setup password.

```text
sqlcmd -S localhost\SQLEXPRESS -E -C -I -b -i init-demo.sql
sqlcmd -S 127.0.0.1,15431 -U sa -C -I -b -i init-demo.sql
```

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

Run the seed once before installing the grading trigger. The seed opens both windows relative to the SQL Server UTC clock. Check `SELECT * FROM dbo.vw_IntegrityIssues` in the application database and investigate any rows before use.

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

### 2. Python and private configuration

Use a new checkout or keep your existing private configuration. Copy the example only if the root `.env` is absent.

**Windows PowerShell**

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**macOS**

```bash
test -f .env || cp .env.example .env
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Edit the root `.env`. Keep `DB_NAME=CourseEnrollmentManagement` and the Driver 18 name. For Windows integrated login use `DB_WINDOWS_AUTH=true` and your instance name. For Docker use `DB_SERVER=127.0.0.1,15431`, `DB_WINDOWS_AUTH=false` and add `DB_USER` and `DB_PASSWORD` for a dedicated SQL login mapped to the database. Have the database owner grant required table operations, view reads and function/procedure execution. Script 10 alone grants only directory access. Reserve certificate trust overrides for local development. Verify permissions with [the security probe](https://github.com/fixthat27/course-and-enrollment-management/blob/9e705113d37cb0e9d548b5016a831f780389dbde/database/tests/security_permissions.sql).

Keep SMTP settings private. Student onboarding by email needs a configured relay. Use preloaded accounts offline.

For a local demo, an empty or missing key or the old example value generates a random key per process. Restarting the backend invalidates those sessions. For multiple workers or persistent sessions, run `python -c "import secrets; print(secrets.token_urlsafe(32))"` once and store the result as `SECRET_KEY` in the private environment shared by those workers. Keep it out of Git.

### 3. Start the application

From `backend/` in the activated environment, run `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`. Check [health](http://127.0.0.1:8000/health), [portal](http://127.0.0.1:8000/ui/), [Swagger UI](http://127.0.0.1:8000/docs) and [OpenAPI JSON](http://127.0.0.1:8000/openapi.json). Swagger assets may require internet access.

## Portal workflows

### Manager bulk import

Open Course catalog, Course offerings or Course classes and choose **Import file**. Download the CSV template for that screen. Fill it in and save as UTF-8 CSV (comma or semicolon) or Excel .xlsx. Use the first worksheet, plain values and text-formatted codes to keep leading zeros. Maximum 500 data rows and 2 MB per file. For large or unsupported workbooks, export the sheet as CSV.

1. Create courses with the existing department name. Leave both weights blank for 50/50 or provide both as decimals totaling 1.00.
2. Open offerings by course code, academic year and semester. The term must already exist.
3. Create classes against open offerings using eligible lecturer codes. Use weekdays 1–7 starting Monday and inclusive HUST periods within one shift. For offerings and classes, blank status defaults to Open.

Review the preview before confirming. The browser reads the file locally and sends one Manager POST per ready row. Server checks still apply. Successful rows stay saved if another row fails. Leaving the screen stops further submissions. Check the list before retrying and submit only missing rows.

Run the import tests from the repository root with `node --test backend/tests/frontend/bulk-import.test.mjs` (Node 22.7+).

### Synthetic accounts

Signing out clears the tab’s session.

Use the demo password documented at the top of the seed script. These addresses belong to the new seed only.

- **Manager** — demo1@example.org. Edit Terms to switch the current period or set course and class windows in UTC+7. Leave both boundaries blank to close a phase. New terms must follow the current term. Course registration includes the entire selected end date in Vietnam. Class registration times use 15-minute intervals. In Course catalog, use Lecturers to manage participation. Assign changes the existing class through PUT. Old records separates non-active accounts, inactive courses, unavailable offerings/classes and past terms from current and future records. Reports provides demand, capacity, enrollment, workload, score distributions and rankings.
- **Student** — demo45@example.org starts with no requests. Select in Course offerings and review or remove in Course requests. After automatic course confirmation, open Class requests to [select, switch or remove a class](docs/CLASS_REGISTRATION.md). IT3020-02 overlaps IT3011-01. IT3020-03 starts when IT3011-01 ends. demo18@example.org has a class draft in IT3011. demo16@example.org has prior-term grades for testing the history contract. Use lowercase email addresses.
- **Lecturer** — demo4@example.org. Classes and Old records use the assignment and grade endpoints in the [integration handoff](docs/INTEGRATION_HANDOFF.md).

### API behavior

The directory accepts sort=department (default), name or code and returns an empty courses array for lecturers without assignments. The legacy endpoints `/student-enrollments` and `/student-enrollments/me` are still available.

**Registration deadlines** — Run FastAPI with lifespan enabled. The worker checks the current term on startup and every 10 seconds. It confirms courses at course_reg_end and assigns seats at class_reg_end in selected_at, id order. Switching changes priority. Full classes leave requests Selected. Keep the term current until processing finishes. NULL windows do not trigger confirmation. Manual lock endpoints have been removed. The backend enforces the 25-credit limit on selection and again on confirmation. A student whose selection fails any check stays Selected as a whole. See the [owner and DTO checklist](docs/INTEGRATION_HANDOFF.md).

### Manager reports

GET /api/v1/manager/reports/{report} requires a Manager token and term_id. All reports return items, total, limit and offset. Use class-capacity for every class, course-demand for conversion and changes since the previous offering, enrollments with optional status, lecturer-workload for all lecturers, grade-statistics for final exam statistics per class and grade-rankings for credit-weighted final exam rankings of completed enrollments. The last two reports use final_score. They do not calculate the course letter grade.

## Testing

Run `python -m pytest tests/unit -q` from the activated backend directory. For SQL tests use separate shells with the same driver and authentication variables, plus a test login with DDL permissions. Never target the portal database. Use a local instance and verify the actual database name first.

**Courses and directory** require an empty `CEM_Courses_Test`. The fixture installs objects inside a transaction and rolls back. Its host check accepts localhost, 127.0.0.1 or dot with an optional instance name, excluding a bare host followed by a comma port. For the container above, the tested value was `127.0.0.1\MSSQLSERVER,15431`. Check the connected server and database before testing.

```powershell
$env:DB_SERVER='localhost\SQLEXPRESS'
$env:DB_NAME='CEM_Courses_Test'
$env:COURSE_SQL_TESTS='1'
python -m pytest tests/integration -q
```

**Registration and grading** require a separate disposable `CEM_Registration_Test`. Create it empty, select it explicitly and run 02–10 above including 05 and all member scripts exactly once. Skip 01 because it switches databases. These tests change the current term and commit data across independent connections. Use a fresh test database for each run.

```bash
export DB_SERVER=127.0.0.1,15431 DB_NAME=CEM_Registration_Test REGISTRATION_SQL_TESTS=1
python -m pytest tests/integration -q
```

Set the same variables with `$env:NAME='value'` in PowerShell or `export NAME=value` in bash/zsh. Enable only one suite at a time. Other opt-in tests will skip. Close the test shell afterwards.

The [demo handover](presentation/final/demo.md) records five failing integration tests at this revision, including profile updates that return HTTP 409. The local container tests used Python 3.13, Driver 18 and SQL Server 2022.

## Scope and limitations

There is no manual student confirmation, official GPA or automatic timetable generation. A new request cannot traverse both phases during a short demo with the default deadlines. Use a seeded locked request for the second phase. Calendar processing requires an active backend and the intended current term.

## License

See [GNU GPL version 3](LICENSE).
