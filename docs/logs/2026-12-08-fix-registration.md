# Log 2026-12-08 — nhánh `fix/registration`

Phạm vi: nghiệp vụ Course Registration (FR-07, FR-08, FR-09) và phần tài liệu, seed liên quan. Người thực hiện: TriNguyen3110, cùng Claude Code. Nhánh tạo từ `main` tại `698de3c`.

## 1. Quyết định đã chốt trong session

| # | Quyết định | Ghi nhận tại |
| --- | --- | --- |
| D1 | Giữ DDL hiện hành trong `database/script/` làm schema chuẩn, không migrate theo ERD 1.2 (`Students.id`, cột dư `student_id`/`course_request_id`, trạng thái `Verified/Studying/Completed/Dropped`, ...) | Đặc tả §1.5, `AGENTS.md` §2 và §5 |
| D2 | Siết hai bảng request: `selected_at` NOT NULL; status chỉ `Selected`/`Locked` (bỏ `Cancelled`); `Selected` ⇔ `locked_at` NULL; `Locked` ⇔ `locked_at` NOT NULL và `>= selected_at` | `02_tables.sql`, `03_constraints.sql`, đặc tả BR-10, §4.3 |
| D3 | Dropped **không** giải phóng chỗ: mọi enrollment của lớp (Verified, Studying, Completed, Dropped) đều chiếm chỗ | Đặc tả BR-15, §5, `AGENTS.md` §6 |

D1–D3 có hiệu lực khi PR của nhánh này được nhóm duyệt.

## 2. Thay đổi theo commit

| Commit | Nội dung |
| --- | --- |
| `fix(db): enforce request status and lock-time constraints` | D2 trong `02_tables.sql`, `03_constraints.sql`; bỏ `Cancelled` khỏi `RequestStatus` (`backend/app/modules/registration/schemas.py`) |
| `docs: align specification and agent guide with the current DDL` | Đặc tả: thêm §1.5, viết lại §4 (bảng khóa, DBML, CHECK, index, đường JOIN) theo DDL; sửa §2.3, BR-02/05/06/09/10/12/14/15/17, query mẫu §5, ví dụ §6, §7 (thêm T27), §9. `AGENTS.md`: bảng schema chuẩn theo DDL, bỏ lệnh cấm `Students.id`. `docs/skills/course-enrollment-audit/SKILL.md`: trỏ tới §1.5 |
| `fix(registration): count Dropped enrollments as occupied seats` | D3. `count_class_enrollments` đếm mọi enrollment; `validate_capacity` không còn trả 500 khi chưa rõ cách đếm Dropped. Bên courses chỉ đổi thông báo lỗi khi giảm capacity dưới sĩ số (logic giữ nguyên, vốn đã đếm mọi enrollment). Cập nhật unit test, integration test, đặc tả, `AGENTS.md`, README |
| `fix(seed): lock course and class requests that already have enrollments` | `05_data.sql`: course request 6–8 và class request 6–8 chuyển `Selected` → `Locked`, có `locked_at` cùng mốc với các dòng khác. Trước đó các dòng này đã có enrollment nên vi phạm BR-12/BR-14, làm student 12, 13, 15 nhận 500 `DATA_INTEGRITY_ERROR`. README: cập nhật mục Known issues |
| `docs: add session log for fix/registration` | File này |

## 3. Tác động database và API

- **Database đã tạo trước đây không tự cập nhật.** Cách đơn giản: tạo lại database test từ `01`–`05`. Nếu muốn giữ database local hiện có, sửa dữ liệu vi phạm trước rồi mới đổi constraint. Ví dụ dưới đây chỉ chạy trên database local của mình, sau khi đã kiểm tra dữ liệu:

  ```sql
  -- 1. Kiểm tra dòng vi phạm (phải xử lý hết trước bước 2)
  SELECT 'course' AS t, id, status, selected_at, locked_at FROM dbo.StudentCourseRequests
  WHERE selected_at IS NULL OR status NOT IN ('Selected','Locked')
     OR (status = 'Selected' AND locked_at IS NOT NULL)
     OR (status = 'Locked' AND (locked_at IS NULL OR locked_at < selected_at))
  UNION ALL
  SELECT 'class', id, status, selected_at, locked_at FROM dbo.StudentClassRequests
  WHERE selected_at IS NULL OR status NOT IN ('Selected','Locked')
     OR (status = 'Selected' AND locked_at IS NOT NULL)
     OR (status = 'Locked' AND (locked_at IS NULL OR locked_at < selected_at));

  -- 2. Đổi constraint (lặp lại tương tự cho dbo.StudentClassRequests)
  ALTER TABLE dbo.StudentCourseRequests DROP CONSTRAINT CK_StudentCourseRequests_LockTime, CK_StudentCourseRequests_Status;
  ALTER TABLE dbo.StudentCourseRequests ALTER COLUMN selected_at DATETIME2 NOT NULL;
  ALTER TABLE dbo.StudentCourseRequests ADD
      CONSTRAINT CK_StudentCourseRequests_Status CHECK (status IN ('Selected', 'Locked')),
      CONSTRAINT CK_StudentCourseRequests_LockTime CHECK (
          (status = 'Selected' AND locked_at IS NULL)
          OR (status = 'Locked' AND locked_at IS NOT NULL AND locked_at >= selected_at));
  ```

- API: `Cancelled` không còn trong enum `status` của OpenAPI registration. Khóa lớp đầy, kể cả khi đầy chỉ vì enrollment Dropped, trả 409 `CLASS_FULL` thay cho 500 `INTERNAL_ERROR`. Không đổi route hay tên field.

## 4. Kiểm chứng đã chạy

| Lệnh / kiểm tra | Kết quả |
| --- | --- |
| `backend/.venv/Scripts/python -m pytest tests/unit -q` | 155 passed (bỏ 1 ca test cho nhánh 500 đã xóa) |
| `COURSE_SQL_TESTS=1`, `DB_NAME=tempdb`: `pytest tests/integration -q` trên SQL Server 2025 local | 12 passed |
| Script kiểm tra tạm, không commit: nạp `02`–`05` vào `tempdb` trong transaction rồi rollback | 35/35 đạt |

Script tạm kiểm tra:
- T27 trên cả hai bảng request. Ca nào bị từ chối cũng do đúng NOT NULL hoặc CHECK của bảng request, không phải do FK.
- Luồng đăng ký thật qua service:
  - chọn course; chọn lớp trước khi khóa course bị từ chối;
  - khóa kỳ, khóa lần hai không đổi gì; xóa request đã khóa bị từ chối;
  - chọn lớp; chọn lớp thứ hai bị từ chối (T11);
  - khóa lớp ra một enrollment `Verified`; khóa lặp trả cùng enrollment (T16).
- Danh sách tiến độ của mọi Student trong seed không còn lỗi.
- 6 kiểm tra bất thường kiểu Q25 trên seed đều ra 0.
- Lớp chỉ có một enrollment Dropped và capacity 1 trả `CLASS_FULL`.

Chưa chạy: test tranh chỗ cuối bằng hai connection độc lập (T14); test trên database dùng chung của nhóm.

## 5. Vấn đề vẫn còn

Ưu tiên giảm dần. Mục có ghi "cần duyệt" thì phải được nhóm đồng ý trước khi làm, theo `AGENTS.md` §4.

| # | Vấn đề | Vị trí | Tác động / đề xuất |
| --- | --- | --- | --- |
| R1 | Chưa có test registration trên SQL Server thật trong repo, kể cả concurrency T14 | `backend/tests/integration/` | Unit test dùng repository giả, không chứng minh được khóa `UPDLOCK, HOLDLOCK`. Đề xuất chuyển script kiểm tra tạm thành test pytest và thêm T14 với hai connection |
| R2 | Thiếu `GET /offerings/{offering_id}/classes` có `enrolled_count`, `remaining_seats` (Q04, Q10) | Module courses; `list_classes_by_offering` có sẵn nhưng chưa có route | Student không biết chọn `class_id` nào. Cần người phụ trách courses; route mới theo đặc tả §6.2 |
| R3 | UI Student chỉ đọc, không chọn/khóa course hay lớp được | `frontend/views.js` | FR-13 và DoD §8 chưa đạt; demo ghi phải dùng Swagger |
| R4 | Thiếu SQL demo Q07, Q13, Q14, Q26 | `database/` | DoD §8 yêu cầu query có mục tiêu và kết quả kỳ vọng |
| R5 | Seed chưa đủ kịch bản §7.1: không có request nháp (Q13, Q14 ra rỗng), mỗi offering chỉ 1 lớp (không demo đổi lớp được), không có lớp đầy hoặc còn 1 chỗ, quy mô nhỏ (8 request so với 100–300). Student 14, người duy nhất chưa có request, đang Suspended | `05_data.sql` | Bổ sung dữ liệu giả lập theo §7.1 |
| R6 | DDL không có UNIQUE `StudentClassRequests.course_request_id` và `StudentEnrollments.class_request_id` | `02_tables.sql` | Hiện chỉ service bảo vệ. Có thể thêm UNIQUE để DB tự chặn — **cần duyệt** |
| R7 | Các route ghi `/courses/*` (capacity, status lớp/offering, ...) chưa có auth và kiểm tra role Manager | Module courses | Ai cũng sửa được điều kiện đăng ký, nên registration mất toàn vẹn |
| R8 | Giảm capacity dưới sĩ số trả `400 {"detail": ...}` thay vì `409 CAPACITY_TOO_SMALL` theo error envelope | `backend/app/shared/http.py`, `courses/class/router.py` | Lệch contract §6.10; thuộc module courses |
| R9 | BR-17 (trùng lịch, `SCHEDULE_CONFLICT`, T19) chưa triển khai | `registration/confirmation/service.py` | Đặc tả vẫn ghi là đề xuất — **cần duyệt** |
| R10 | Thiếu `/student/enrollments`, `/student/schedule`, `/student/history` (FR-10); module enrollment đang dùng `/student-enrollments/me` | Module enrollment | Bước cuối của demo đăng ký |
| R11 | Chưa có quy trình chuyển sang `Studying`/`Dropped`; chưa rõ ngữ nghĩa offering/lớp `Ongoing`, `Close` | DDL, đặc tả §2.3 | Giữ Proposed; API hiện không tạo các giá trị này |
| R12 | Lecturer 8 có `Users.status = 'Inactive'` nhưng đang phụ trách lớp 5 trong seed | `05_data.sql` | BR-06 chỉ kiểm tra lúc phân công. Nhóm cần xác nhận đây là kịch bản cố ý hay lỗi seed |
| R13 | Ảnh ERD `design/Relational database.png` chưa khớp DDL | `design/` | Đặc tả đã ghi DDL là chuẩn; nên vẽ lại ảnh để tránh nhầm |
| R14 | Response Pydantic vẫn khai báo `selected_at` nullable dù DB là NOT NULL | `registration/schemas.py`, `course/schemas.py` | Không gây lỗi. Siết lại sẽ đổi OpenAPI, nên làm cùng lần cập nhật contract |
| R15 | Seed dùng tên miền `hust.edu.vn` và họ tên giống thật | `05_data.sql` | `AGENTS.md` §5 yêu cầu dữ liệu giả lập; nhóm xác nhận không có dữ liệu cá nhân thật |
