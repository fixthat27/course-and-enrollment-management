# Team 5 demo and submission checklist

**University Course & Enrollment Management** · SOICT · Semester 20261 · Class 171192

Instructor Nguyễn Hồng Phương · Team leader Nguyễn Duy Tân

**29 December 2026, 07:00–07:15** · Main `e9a55fc4271550a65b48236a8ce475fe2a7edf4d`. The prepared Mac uses this application revision. The publication commit updates documentation and media only.

## Before entering the room

- [ ] Open [PowerPoint](Course-Enrollment.pptx) and [PDF](Course-Enrollment.pdf) locally. Keep [the Chen ERD](../../design/ERD.png) available for zooming. If PowerPoint changes fonts or image placement, present the PDF.
- [ ] On the prepared Mac, double-click **Start Demo.command** in `~/CEM-Demo`. It starts Docker Desktop if necessary, starts the existing `cem29-server` container, waits for SQL Server and opens [the portal](http://127.0.0.1:8129/ui/) after [health](http://127.0.0.1:8129/health) confirms database connectivity. Run it again to reopen the portal. It never pulls images or runs initialization scripts.
- [ ] Keep Docker Desktop, Python 3.13, ODBC Driver 18 and the existing SQL Server 2022 container (port 15431) installed. The local Python environment and application source are under `~/CEM-Demo`. The backend allows loopback traffic only. Use the portal and local PDF offline. SMTP and Swagger assets are outside this demo.
- [ ] If startup fails, read the Terminal message and `~/CEM-Demo/server.log`. Keep the private folder and its environment files off the projector and out of submissions. Another machine requires the [README setup](../../README.md) in advance.
- [ ] Open three independent tabs at [the portal](http://127.0.0.1:8129/ui/). Sign in shortly before presenting. Use the synthetic password from the header of database/script/05_data.sql. Check the current term is 2026 semester 1 and class registration is open. Avoid changing deadlines or completing records during the talk.
- [ ] Double-click **Check Seats.command** in the same folder to run the read-only checks. The equivalent command from the repository root follows. It uses the container's own environment without displaying a password. Alternatively run [demo.sql](demo.sql) in a SQL editor against the isolated demo database.

```bash
docker exec -i cem29-server sh -c 'SQLCMDPASSWORD="$MSSQL_SA_PASSWORD" /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -d CourseEnrollmentManagement -b -W' < presentation/final/demo.sql
```

## Running order

| Elapsed | Presenter action |
|---|---|
| 00:00–01:30 | Slides 1–5. Ask when a student actually has a seat. Introduce each responsibility. |
| 01:30–04:15 | Slides 6–9. Trace the two requests. Explain that composite uniqueness still allows multiple children for one parent. |
| 04:15–07:30 | Slides 10–14. Explain the class row lock, count only enrollment IDs and compare class occupancy with course demand. Mention the five failing tests. |
| 07:30–09:30 | **Student** demo18@example.org, Class requests. IT3011-02 is Selected. IT3011-04 is full. Switch to IT3011-01 and show that priority resets and the request still awaits confirmation. |
| 09:30–11:00 | **SQL** Run demo.sql. Look for IT3011-01, Selected and two NULLs. The class still has 3 enrollments and 57 available seats. The worker processes requests in selected_at, id order when the real window ends. |
| 11:00–12:30 | **Lecturer** demo4@example.org, Classes, IT3011-01. Show SV10’s completed grade. Compare SV9’s blank final with [the saved example](screenshots/13-lecturer-weighted-grade.png). The trigger used 8.5 × 0.40 + 9 × 0.60 = 8.8, an A. Leave SV9 unchanged. Missing scores stay NULL. |
| 12:30–14:00 | **Manager** demo1@example.org, Reports, Course demand. IT3011 has 8 requests, 7 locked and 5 enrollments across classes. Return to the student tab and switch back to IT3011-02 for the next run. This changes selection time. |
| 14:00–15:00 | Slide 15. Recap the last-seat test, then take questions. If the portal stalls, use slides 6, 11, 12 and 14 as recorded evidence. |

## Evidence and exceptions

The [screenshot set](screenshots/) contains 25 distinct 1920 × 1080 captures from the running portal. Use 01 for login, 02–09 for Student, 10–14 for Lecturer and 15–25 for Manager. Student opens on Course catalog and Manager on Accounts. Neither role has a separate dashboard.

- Slide 4 uses demo9’s schedule. Slide 6 uses demo18’s draft. Slide 12 shows SV9 after a temporary score save in the capture database. Slide 14 uses the Manager’s course demand report. The portal displays the component scores and letter. The slide explains the calculation.
- To replay the additional screens, use demo45 for a new course selection, demo16 for History and grades, and demo5 for Old records, LAB-21. All account names use @example.org. The registration windows in screenshots reflect capture time. The prepared demo has its own active windows.

- Python unit suite 261 passed. Node frontend suite 25 passed. Registration opt-in 40 passed and 52 skipped. Courses opt-in 47 passed, 5 failed and 40 skipped. The two opt-ins cover 92 distinct SQL tests. The last-seat race, repeat lock, rollback and concurrent credit checks passed.
- Two direct class UPDATE tests received ODBC warning 8153 instead of expected 51103. Student and lecturer department clearing and a Manager code edit returned 409 instead of 200. Avoid claiming these updates work. See backend/tests/integration/test_courses_sqlserver.py and test_student_account_sqlserver.py.
- Verified health, OpenAPI, three real portal sessions, both class switches (HTTP 200), the capacity query and the sample grade. The fresh demo returned zero rows from vw_IntegrityIssues. The demo does not wait for the real deadline.

## Submission

- [x] Match the cover and roster to Team 5 in DBLab20261_TeamList. See the [README](../../README.md) for all four IDs and responsibilities.
- [ ] Create a clean staging directory. From a clean checkout of the published main commit, run the commands below using an empty destination. The archive includes the pinned application, documentation and presentation files. Include the design folder with the Chen ERD and relational diagram.

```bash
mkdir "5_Nguyễn Duy Tân"
git archive HEAD | tar -x -C "5_Nguyễn Duy Tân"
zip -r "5_Nguyễn Duy Tân.zip" "5_Nguyễn Duy Tân"
```

- [ ] Check that the ZIP has a single top-level folder. Keep .env.example and exclude private configuration, credentials, logs, virtual environments and database files. Never archive `~/CEM-Demo`. Reopen the slides and PDF offline before submission.
