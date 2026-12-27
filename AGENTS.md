# AGENTS.md — Course & Enrollment Management

## 1. Purpose and scope

Hướng dẫn bắt buộc cho AI coding agent khi làm việc trong repository. Áp dụng cho toàn bộ dự án, trừ khi có hướng dẫn cụ thể hơn trong thư mục con đã được nhóm phê duyệt. Mục tiêu: database đúng, nghiệp vụ nhất quán, code dễ hiểu, thay đổi nhỏ và dễ review. Agent hỗ trợ nhóm, không tự quyết định yêu cầu sản phẩm hoặc kiến trúc.

## 2. Source of truth

- Đọc `Course_Enrollment_Management_1.2.md` trước khi triển khai; đặc biệt FR-01–13, BR-01–20, schema mục 4, SQL demo mục 5, API contract mục 6, tests mục 7 và các quyết định chưa chốt mục 9. Nếu tài liệu được chuyển thư mục, tìm theo tên trong repository.
- Đối chiếu ERD (`Relational database.png` nếu có), DDL/migration thực tế, code và tests hiện hành. Không dùng schema 1.1. Nhóm đã chốt giữ DDL hiện hành trong `database/script/` (đặc tả mục 1.5): khi ERD khác DDL, DDL là chuẩn cho tên bảng/cột, khóa, constraint và miền trạng thái.
- Các trạng thái, constraint bổ sung và chính sách được ghi là đề xuất trong đặc tả 1.2 không mặc nhiên là quyết định đã duyệt. Nếu tác vụ phụ thuộc vào chúng, kiểm tra quyết định đã được nhóm ghi nhận; nếu chưa có, nêu phương án và hỏi trước khi triển khai phần phụ thuộc. Có thể tiếp tục phần độc lập.
- Khi yêu cầu, schema, API contract hoặc code mâu thuẫn, chỉ rõ vị trí và tác động. Không tự sửa tài liệu để hợp thức hóa code, không âm thầm chọn một bên. Yêu cầu mới làm thay đổi đặc tả cần được nhóm xác nhận và cập nhật tài liệu cùng code.
- Không bịa bảng, cột, endpoint, dữ liệu, kết quả test hoặc tính năng đã hoàn thành. Nếu thiếu tài liệu, báo rõ.

## 3. Technology and engineering principles

- Frontend: HTML, CSS, JavaScript, Bootstrap; backend: Python, FastAPI; database: Microsoft SQL Server (T-SQL).
- Dùng data-access hiện có của nhóm (SQLAlchemy hoặc pyodbc). Nếu chưa chọn, đề xuất để nhóm quyết định; không kết hợp hai hướng tùy tiện.
- Tách route/API, validation, business logic/transaction và data access theo cấu trúc hiện có. Không đặt nghiệp vụ quan trọng trong frontend hoặc nhồi mọi logic vào route.
- Ưu tiên KISS, DRY có chừng mực, YAGNI; đặt tên rõ ràng, hàm nhỏ, comment giải thích lý do của logic khó. Không tạo abstraction chỉ để dự phòng.
- Không tự thêm framework, dependency, Docker, microservices, message queue, cache hoặc thay đổi stack. Không chuyển SQL Server sang database khác để thuận tiện.
- Tên code và API bằng tiếng Anh, nhất quán với repository; giải thích cho nhóm bằng tiếng Việt, giữ nguyên thuật ngữ kỹ thuật.

## 4. Working protocol and approval gates

### Phạm vi tích hợp đã chốt ngày 27/12/2026

- Xem [contract bàn giao](docs/INTEGRATION_HANDOFF.md) và kiểm tra OpenAPI thực tế trước khi ghi nhận tiến độ. Tân quản lý DDL nền 02–09, migration, registry, courses, facility, reports, FE và docs. Thịnh quản lý identity, danh bạ giảng viên, RBAC và SMTP. Trí quản lý đăng ký học phần, lịch và lịch sử. Khánh quản lý đăng ký lớp, enrollment và tính điểm. Không tự làm thay module khác khi chưa được giao.
- DB mới chạy 01–09. DB có dữ liệu dùng script nâng cấp riêng với mapping trọng số từng course_code và lựa chọn kỳ tường minh. Không chạy lại seed, tự backfill một tỷ lệ cố định hoặc ghi đè điểm lịch sử.
- Không thêm Admin, fake clock, Manager accept, GradeAuditLogs hay audit trigger. Giữ trường lecturer cho lệnh ghi legacy. Bỏ lọc chính xác theo tên giảng viên. UI dùng nhãn nghiệp vụ, không yêu cầu nhập ID nội bộ.

### Before coding

1. Đọc hướng dẫn, đặc tả và các file liên quan; kiểm tra `git status`, thay đổi chưa commit, cấu trúc repo và tests.
2. Xác định mục tiêu, phạm vi, FR/BR/API liên quan, tiêu chí nghiệm thu và trường hợp lỗi.
3. Với tác vụ nhiều bước, đưa kế hoạch ngắn: file dự kiến sửa, cách triển khai, tác động database/API và test. Với tác vụ nhỏ rõ ràng, có thể triển khai trực tiếp.
4. Không ghi đè công việc của thành viên khác; nếu thay đổi chưa commit xung đột trực tiếp với tác vụ, dừng phần xung đột và hỏi nhóm.

### Require explicit approval BEFORE execution

- Thêm/xóa/đổi tên bảng, cột, kiểu dữ liệu, PK/FK, UNIQUE, CHECK, DEFAULT; thay đổi migration hoặc dữ liệu đã triển khai.
- Đổi nghiệp vụ, state machine, phân quyền, chính sách điểm, route, payload/response hoặc error code gây breaking change.
- Thêm dependency, đổi kiến trúc, thay đổi cấu trúc repository diện rộng hoặc refactor ngoài phạm vi.
- Chạy thao tác phá hủy dữ liệu (DROP, TRUNCATE, DELETE/UPDATE hàng loạt), reset database, chạy migration trên môi trường dùng chung, production hoặc truy cập secret ngoài phạm vi.
- Commit, push, merge, rebase, force-push, reset --hard, xóa branch hoặc triển khai lên môi trường từ xa. Chỉ thực hiện hành động cụ thể đã được yêu cầu/phê duyệt.

Một yêu cầu rõ ràng đã phê duyệt chính xác thay đổi là đủ; không hỏi lại vô ích. Không coi yêu cầu sửa một bug là quyền thay đổi cả schema. Không mở rộng phạm vi chỉ vì phát hiện vấn đề khác: ghi vào mục follow-up.

### During and after coding

- Sửa ít file nhất cần thiết; không format/refactor hàng loạt hoặc thay đổi hành vi không liên quan.
- Cập nhật test và tài liệu liên quan khi thay đổi đã được duyệt. Không sửa test chỉ để bỏ qua lỗi, không hardcode dữ liệu để demo qua.
- Review diff, chạy tests phù hợp, kiểm tra không có secret và không có thay đổi ngoài phạm vi. Không tuyên bố hoàn tất nếu chưa kiểm tra được tiêu chí nghiệm thu.

## 5. Database guardrails

### Canonical schema (13 tables, theo DDL hiện hành)

| Table | Key / important relation |
| --- | --- |
| Users | id; email, role, status |
| Departments | id |
| Students | id = PK/FK → Users.id; student_code, status |
| Lecturers | id = PK/FK → Users.id |
| Managers | id = PK/FK → Users.id |
| Courses | department_id → Departments.id, credits, progress_weight, final_weight |
| Terms | academic_year, semester, is_current, course_reg_start/end, class_reg_start/end |
| CourseOfferings | course_id, term_id (unique pair) |
| CourseClasses | offering_id, lecturer_id → Lecturers.id (NOT NULL); class_code unique |
| LecturersCourseParticipations | lecturer_id, course_id (unique pair) |
| StudentCourseRequests | student_id → Students.id; offering_id (unique pair) |
| StudentClassRequests | course_request_id, student_id (dư thừa), class_id; unique (student_id, class_id) |
| StudentEnrollments | course_request_id (dư thừa), class_request_id; unique pair; progress_score, final_score, letter_grade |

- Không dùng `Students.user_id`, `Lecturers.user_id`, `LecturerCourseParticipations` (tên trong ERD), `CourseSections`, `StudentEnrollments.request_id`, `section_id`, `enrolled_at`, `Users.username` hoặc các thuộc tính cũ đã loại bỏ.
- DDL không có UNIQUE `StudentClassRequests.course_request_id` hay `StudentEnrollments.class_request_id`: "tối đa một class request cho mỗi course request" và "tối đa một enrollment cho mỗi class request" phải được service kiểm tra dưới khóa trong transaction. Cột dư `StudentClassRequests.student_id` và `StudentEnrollments.course_request_id` phải khớp bản ghi cha; dữ liệu lệch là lỗi toàn vẹn, không tự sửa.
- Request: status chỉ `Selected`/`Locked`; `selected_at` NOT NULL do server ghi; Selected ⇔ `locked_at` NULL, Locked ⇔ `locked_at` NOT NULL và `>= selected_at` (CHECK trong DDL). Enrollment: `Verified` (mặc định khi khóa lớp), `Studying`, `Completed`, `Dropped`; quy trình chuyển sang Studying/Dropped chưa chốt.
- Đường JOIN chính: `StudentEnrollments.class_request_id → StudentClassRequests.id → StudentCourseRequests.id → Students.id → Users.id` (qua `StudentClassRequests.course_request_id` và `StudentCourseRequests.student_id`). Nhánh lớp: `StudentClassRequests.class_id → CourseClasses.id → CourseOfferings.id → Courses.id / Terms.id` qua các FK tương ứng. Kiểm tra offering của course request và lớp phải khớp.
- Dùng parameterized SQL/ORM; không nối chuỗi input vào SQL. Dùng T-SQL tương thích SQL Server; không dùng LIMIT, RETURNING hoặc cú pháp riêng PostgreSQL/MySQL.
- Bảo toàn PK/FK, NULL, UNIQUE và các constraint đã duyệt. Kiểm tra liên bảng trong service/stored procedure và transaction; không giả định CHECK kiểm tra được bảng khác.
- Không lưu dư thừa sĩ số, tên khoa, lịch sử học tập hoặc dữ liệu có thể truy vấn từ quan hệ. Không xóa cứng dữ liệu có tham chiếu hoặc phá lịch sử; không tự thêm cascading delete.
- Seed data có chủ đích, giả lập, không chứa dữ liệu cá nhân thật; scripts chạy theo thứ tự FK. Không sửa seed để che lỗi nghiệp vụ. Test phá dữ liệu chỉ trên database test riêng hoặc transaction rollback được kiểm soát.
- Query demo cần thể hiện SQL thực sự: JOIN, GROUP BY/HAVING, EXISTS/NOT EXISTS, CTE, window functions. Không thay thế báo cáo SQL bằng việc tải toàn bộ bảng về Python/JS để tính toán.
- Kiểm tra cardinality, NULL, lớp trống, đếm trùng khi JOIN; COUNT khóa non-null với LEFT JOIN, pre-aggregate khi nhiều nhánh 1-N. Không dùng DISTINCT để che lỗi JOIN.

## 6. Business invariants

Các quy tắc dưới đây tóm tắt đặc tả 1.2; những chính sách còn đề xuất phải được xác nhận theo mục 2 trước khi triển khai.

### Account and authorization

- Mỗi Users có đúng một hồ sơ phù hợp role Student/Lecturer/Manager; tạo account + profile trong cùng transaction. Không tùy tiện đổi role. Kiểm tra Users.status và quyền trên từng đối tượng ở backend.
- Student chỉ thao tác request, enrollment và điểm của chính mình (chỉ đọc điểm). Manager không đăng ký hoặc khóa thay Student. Lecturer chỉ xem roster/nhập điểm của lớp mình được phân công, không phải tất cả lớp của course mình tham gia.

### Course and class registration

- Phân biệt Courses (catalog), CourseOfferings (course mở theo term) và CourseClasses (lớp cụ thể).
- Chỉ Manager chọn kỳ hiện tại qua sp_SetCurrentTerm. Tối đa một kỳ is_current=1. Cửa sổ riêng theo từng phase, cặp NULL là đóng, nếu có thời điểm thì start ≤ SYSUTCDATETIME() < end. Nhập/hiển thị Asia/Ho_Chi_Minh. Hết hạn trả 409 REGISTRATION_CLOSED cho thao tác ghi của Student. FastAPI tự chốt học phần theo kỳ và chốt lớp theo selected_at, id khi hết hạn tương ứng. Hết chỗ giữ Selected. Không có API Student khóa thủ công, không tự mở lại dữ liệu đã đóng. Lịch sử theo is_current=0.
- Tổng Selected + Locked tối đa 25 tín chỉ mỗi Student/kỳ. Kiểm tra dưới khóa dòng Students cùng transaction, vượt trả 409 CREDIT_LIMIT_EXCEEDED.
- Phase 1: tạo StudentCourseRequests Selected, khóa theo term thành Locked; chỉ bỏ chọn khi Selected. Không tự suy diễn đã khóa cả giai đoạn của một Student/term: schema không lưu trạng thái đó.
- Phase 2: chỉ chọn lớp nếu course request của chính Student đã Locked; lớp thuộc đúng offering. Một course request có tối đa một class request. Chỉ đổi/xóa lựa chọn lớp khi Selected.
- Lựa chọn lớp không giữ chỗ; khi khóa phải kiểm tra lại trạng thái Active/Open, quyền, offering, sức chứa và điều kiện lịch nếu đã duyệt. Không tạo enrollment trực tiếp từ frontend.
- Khóa class request + ghi locked_at + tạo đúng một enrollment Verified là một transaction; rollback toàn bộ khi lỗi. Lock lặp trả enrollment đã có theo contract, không tạo trùng. Không sửa/xóa request Locked hoặc hủy enrollment sau khóa trong phạm vi demo.
- Sĩ số = số enrollment mọi trạng thái qua class request (BR-15); Selected không chiếm chỗ; Completed và Dropped không giải phóng chỗ. Không cho giảm capacity dưới sĩ số. Không đổi quan hệ offering/course/term khi có dữ liệu phụ thuộc theo BR-16.
- BR-17 kiểm tra khi chọn/đổi lớp với cả nháp khác và enrollment chưa Dropped, kiểm tra lại khi tự chốt lớp, cùng term, cùng ngày, `new.start_time < old.end_time AND old.start_time < new.end_time`; hai ca nối tiếp không trùng. Kiểm tra đủ thông tin lịch trước khi khóa.

### Transaction and concurrency

- Không chỉ COUNT rồi INSERT ở READ COMMITTED: hai request có thể cùng lấy chỗ cuối. Theo mục 3.3, serialize theo dòng lớp bằng `UPDLOCK, HOLDLOCK` hoặc cơ chế tương đương được duyệt, trên cùng connection/transaction. Đọc lại điều kiện sau khi lấy khóa; mọi đường ghi có ảnh hưởng sức chứa phải phối hợp khóa.
- Nếu kiểm tra trùng lịch, serialize các thao tác khóa lớp của cùng Student. Thống nhất thứ tự khóa giữa các luồng; rollback khi lỗi, retry deadlock có giới hạn. UNIQUE không thay thế kiểm tra capacity.
- Kiểm thử đồng thời bằng ít nhất hai connection độc lập: tranh chỗ cuối chỉ một enrollment mới được commit; test lock lặp, rollback và cập nhật capacity cạnh tranh.

### Lecturer participation and grades

- LecturersCourseParticipations chỉ là quan hệ lecturer-course, không phải lịch sử duyệt nguyện vọng, không có term/status. Theo demo đề xuất Manager quản lý participation.
- Phân công lớp chỉ cho Lecturer Active có participation của course tương ứng; bảo vệ participation đang được sử dụng và lớp đã có enrollment theo BR-07.
- Điểm progress_score/final_score trong [0,10] hoặc NULL (chưa có điểm, không phải 0). Hai trọng số DECIMAL(3,2) không DEFAULT, bắt buộc khi tạo, tổng 1.00. Manager chỉ đặt trọng số khi tạo học phần. Service và trigger set-based chặn mọi thay đổi sau đó, kể cả khi chưa có điểm. Chỉ xóa và tạo lại khi không có tham chiếu. Áp dụng công thức và ngưỡng BR-19, không nhận letter_grade từ client. PATCH điểm trước POST complete. Không tính GPA chính thức. Hoàn tất enrollment theo BR-19 và contract; không tự mở lại Completed.
- Thời điểm xác nhận enrollment lấy từ StudentClassRequests.locked_at; không tự thêm enrolled_at.

## 7. API and security rules

- Bám mục 6 của đặc tả: base `/api/v1`, FastAPI/Pydantic validation, JSON; endpoint mới hoặc contract thay đổi phải được duyệt. Không tự tạo route trùng chức năng.
- Giữ nguyên method/path, field name, kiểu dữ liệu, required/optional/null và response shape. Phân biệt PATCH bỏ qua trường với gửi null; validate theo contract. Datetime UTC ISO 8601, date/time theo format đã định.
- Lấy user_id/role từ danh tính đã xác thực; không tin role, student_id hay lecturer_id tự khai từ client. Kiểm tra object ownership (chống IDOR). Các endpoint Manager được chọn đối tượng theo contract.
- Login bằng email/password; hash mật khẩu an toàn bằng cơ chế hiện có đã duyệt. Không lưu password plaintext; không trả password_hash, token, secret trong log hoặc response ngoài contract. Không commit `.env` chứa secret; dùng biến môi trường và `.env.example` với placeholder.
- HTTP theo đặc tả: 201 create, 200 read/update/lock, 204 delete không body, 401 chưa xác thực, 403 thiếu quyền, 404 không tồn tại/không thuộc sở hữu Student, 409 xung đột nghiệp vụ, 422 validation. Error envelope `{"error":{"code":"CLASS_FULL","message":"...","details":{}}}`; dùng đúng error code theo mục 6.10, không trả lỗi SQL thô.
- List response: items, total, limit, offset; default 20, max 100, thứ tự ổn định. Áp dụng filter term/status đúng ngữ cảnh; lịch sử không bị ẩn vì course Inactive hoặc offering/lớp không còn Open.
- CORS, cấu hình auth và credential theo môi trường; không vô hiệu hóa xác thực, mở quyền toàn bộ hoặc dùng mock auth để bỏ qua kiểm thử bảo mật.

## 8. Testing and definition of done

- Trước khi sửa bug, tái hiện lỗi hoặc mô tả test thất bại kỳ vọng; sau sửa chạy lại. Viết test cho happy path, input sai, thiếu quyền, ownership, NULL, duplicate, boundary và rollback tùy tác vụ.
- Dùng SQL Server thật ở môi trường test cho constraint, T-SQL và concurrency. SQLite/mock không chứng minh được hành vi khóa SQL Server. Dùng pytest cho API/business logic và SQL scripts cho schema/query demo.
- Kiểm thử trọng tâm: account/profile sai role, FK/UNIQUE, course chưa Locked, lớp khác offering, class Closed, class đầy, lock lặp, rollback, tranh chỗ cuối, phân công không có participation, lecturer khác lớp, điểm ngoài miền, lịch sử và báo cáo không đếm trùng.
- Kiểm tra Swagger/OpenAPI và response thực tế; frontend chỉ cần đủ minh họa workflow, không giả lập thành công khi API lỗi.
- Chạy lệnh test/lint/build theo README và cấu hình repo thực tế. Không bịa command hoặc tự cài tool khi chưa cần. Nếu thiếu SQL Server, dependency hoặc credential, chạy phần khả thi và ghi chính xác phần chưa test cùng lý do; không ghi Passed cho test chưa chạy.
- Hoàn thành khi tiêu chí nghiệm thu đạt, diff đúng phạm vi, test có bằng chứng, tài liệu/contract nhất quán và không có secret. Nếu còn blocker, đánh dấu partial/blocked.

## 9. Git and team collaboration

- Không sửa file của thành viên khác ngoài phạm vi tác vụ; bảo toàn thay đổi local. Không dùng lệnh Git phá hủy để làm sạch working tree.
- Khi được yêu cầu commit, dùng commit nhỏ theo mục đích, Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `refactor:`); không gộp thay đổi không liên quan.
- Khi được yêu cầu tạo PR, mô tả FR/BR liên quan, thay đổi schema/API nếu có, test đã chạy, rủi ro và cách reviewer kiểm tra. Không tự merge.
- Mỗi thay đổi nghiệp vụ phải truy vết được tới đặc tả hoặc quyết định nhóm. Tài liệu chưa thống nhất phải ghi Proposed, không đánh dấu Approved thay con người.

## 10. Agent response format

Sau mỗi tác vụ coding, báo cáo ngắn gọn theo mẫu (bỏ mục không liên quan):

```text
Status: Completed / Partial / Blocked
Summary: Đã làm gì và lý do.
Requirements: FR/BR/Q/API liên quan.
Changed files: đường dẫn — nội dung thay đổi.
Database/API impact: None hoặc chi tiết thay đổi đã được duyệt.
Verification: lệnh đã chạy + kết quả thật; phần chưa chạy + lý do.
Review notes: giả định, rủi ro, quyết định cần nhóm xác nhận.
Next step: chỉ đề xuất nếu cần.
```

Không dùng báo cáo dài để che việc chưa hoàn thành. Khi chỉ được hỏi giải thích/review, không tự sửa code. Khi review, ưu tiên lỗi correctness, integrity, security, concurrency và contract; nêu file/dòng, hậu quả, cách khắc phục; phân biệt lỗi với đề xuất cải tiến.

## 11. Out of scope by default

Không tự triển khai học phí, tích hợp hệ thống trường, realtime notification, tự động xếp lịch toàn trường, lịch nhiều buổi, đồng giảng dạy, lịch sử duyệt nguyện vọng, cửa sổ ngoài hai cặp thời điểm của Terms, hủy/đăng ký lại sau khóa, GPA chính thức hoặc kiến trúc phân tán. Đề xuất riêng nếu nhóm yêu cầu, không âm thầm mở rộng schema.

**Priority:** Correctness and data integrity > security and contract consistency > testability > simplicity > UI polish. Không đánh đổi tính đúng đắn hoặc bảo mật để demo nhanh.
