# Course & Enrollment Management 1.2

> Tài liệu tổng quan và đặc tả triển khai — cập nhật theo Relational Database mới (13 bảng). Các quyết định ngày 27/12/2026 được ghi tại §1.5. Những nội dung còn ghi Proposed cần nhóm xác nhận riêng. Xem [tiến độ và DTO theo người phụ trách](INTEGRATION_HANDOFF.md) trước khi tích hợp.
>
> **Schema vật lý:** DDL trong `database/script/02_tables.sql` – `04_indexes.sql` là nguồn chuẩn cho tên bảng, tên cột, kiểu, khóa, UNIQUE, CHECK và miền trạng thái. Mục 1.5 ghi quyết định giữ DDL hiện hành và các điểm khác với ERD (`design/Relational database.png`). Khi viết SQL hoặc code, dùng tên theo DDL; không dùng tên chỉ có trong ERD như `Students.user_id` hoặc `LecturerCourseParticipations`.

## 1. Tổng quan dự án

### 1.1 Bài toán

Hệ thống quản lý học phần và đăng ký lớp học liên kết người dùng, khoa/viện, học phần, học kỳ, lớp học, giảng viên, lựa chọn học phần, lựa chọn lớp và kết quả học tập. Mục tiêu chính là thiết kế cơ sở dữ liệu quan hệ hợp lý, thể hiện khả năng truy vấn SQL Server và triển khai các nghiệp vụ đảm bảo toàn vẹn dữ liệu, thay vì xây dựng giao diện phức tạp.

### 1.2 Mục tiêu

- Triển khai đúng schema 13 bảng, sử dụng PK, FK, UNIQUE, CHECK, DEFAULT và transaction.
- Phân biệt rõ catalog học phần, học phần mở theo kỳ, lớp cụ thể, yêu cầu đăng ký và enrollment chính thức.
- Quản lý giảng viên tham gia học phần và phân công giảng dạy từng lớp.
- Xây dựng dataset đủ phong phú để demo JOIN, GROUP BY, HAVING, subquery, EXISTS/NOT EXISTS, CTE, window functions và transaction.
- Xây dựng FastAPI REST API và giao diện Bootstrap đơn giản; ưu tiên database và SQL.

### 1.3 Công nghệ

- **Frontend:** HTML, CSS, JavaScript, Bootstrap.
- **Backend:** Python, FastAPI, REST API.
- **Database:** Microsoft SQL Server.
- **Công cụ:** VS Code, SSMS, Git, GitHub.
- **Data access:** pyodbc với truy vấn có tham số.
- **Testing:** SQL scripts trong SSMS, pytest cho API và business logic.

Không bắt buộc Docker, microservices, message queue hoặc cache.

### 1.4 Thay đổi so với phiên bản 1.1

| Thay đổi | Ý nghĩa |
| --- | --- |
| Thêm `Managers` | Manager có hồ sơ riêng như Student và Lecturer. |
| Thêm `LecturerCourseParticipations` | Biểu diễn quan hệ nhiều-nhiều giữa giảng viên và học phần. |
| Đổi `CourseSections` thành `CourseClasses` | Thống nhất tên lớp theo schema mới. |
| Thêm `StudentClassRequests` | Tách lựa chọn lớp và thao tác khóa lớp khỏi enrollment chính thức. |
| `StudentEnrollments.class_request_id` | Enrollment tham chiếu yêu cầu lớp, không tham chiếu trực tiếp course request hoặc class. |
| `Students`, `Lecturers`, `Managers` dùng ID tài khoản làm PK/FK | ID hồ sơ chính là ID tài khoản; bỏ ID hồ sơ độc lập. ERD đặt tên cột `user_id`; DDL hiện hành đặt tên `id` (mục 1.5). |
| Cập nhật thuộc tính | Bỏ username, department_code, title_vie, ngày bắt đầu/kết thúc kỳ, status riêng của hồ sơ và enrolled_at; đổi sex thành gender; thêm progress_score; các cột selected_at là bắt buộc. |

### 1.5 Quyết định schema: giữ DDL hiện hành

- **2026-11-28 (identity):** `Students.id`, `Lecturers.id`, `Managers.id` là PK đồng thời FK → `Users.id`; `Students` có cột `status` riêng (xem `docs/IDENTITY_MODULE.md`).
- **2026-12-08 (registration, nhánh `fix/registration`, có hiệu lực khi PR được nhóm duyệt):** giữ toàn bộ DDL hiện hành thay vì migrate theo ERD 1.2. Chỉ siết ràng buộc của hai bảng request: `selected_at NOT NULL`; status chỉ gồm `Selected`, `Locked` (bỏ `Cancelled`); CHECK `Selected` ⇔ `locked_at IS NULL`, `Locked` ⇔ `locked_at IS NOT NULL AND locked_at >= selected_at`.

- **2026-12-27 (Tân xác nhận)** — Giữ 13 bảng, mở rộng Terms với cờ kỳ hiện tại và hai cửa sổ UTC, Courses với hai trọng số bắt buộc. Áp dụng BR-11, BR-19 mới, giới hạn 25 tín chỉ, lọc literal và báo cáo thống kê. Không thêm vai trò Admin, đồng hồ giả, duyệt thay Student, bảng hay trigger audit. Giữ trường lecturer cho ghi legacy. Các thay đổi thuộc module khác được bàn giao theo [contract tích hợp](INTEGRATION_HANDOFF.md).
- DB trống chạy 01–10, gồm cả script của Khánh và Thịnh, theo [README](../README.md). DB đã có dữ liệu cần backup, mapping từng môn và quyết định kỳ hiện tại trước khi chạy [migration](../database/migrations/001_term_windows_course_weights.sql). Hai cửa sổ mặc định đóng khi nâng cấp. Không thay đổi điểm lịch sử.

Các điểm DDL khác ERD/bản 1.2 ban đầu. Mục 2–5 và 7 đã được hiệu chỉnh theo bảng này. Tên field trong API contract (mục 6, ví dụ `credit`, `user_id` trong profile) là hợp đồng HTTP, không phải tên cột; thay đổi chúng cần quyết định riêng.

| Chủ đề | ERD / bản 1.2 ban đầu | DDL hiện hành (chuẩn) | Hệ quả cho code |
| --- | --- | --- | --- |
| Khóa hồ sơ | `Students/Lecturers/Managers.user_id` | `id` (PK, FK → `Users.id`, `ON DELETE CASCADE`) | JOIN `Students s ON s.id = ...`; `student_id`/`lecturer_id` ở các bảng khác tham chiếu `Students.id`/`Lecturers.id` |
| Hồ sơ Student | Không có status | `Students.status` ∈ Undergraduate, Graduate, Postgraduate | Không thay thế `Users.status` cho quyền đăng nhập |
| Tên bảng participation | `LecturerCourseParticipations` | `LecturersCourseParticipations` | Dùng tên DDL trong SQL |
| `CourseClasses` | `lecturer_id`, room, lịch nullable; `class_code` unique trong offering | `lecturer_id`, `room`, `day_of_week`, `start_time`, `end_time` NOT NULL; `class_code` UNIQUE toàn bảng; `capacity` 1–800 | Mọi lớp luôn có giảng viên và lịch; không thể bỏ phân công bằng NULL |
| `StudentClassRequests` | Chỉ `course_request_id` (UNIQUE) | Thêm `student_id` (FK → `Students.id`); UNIQUE `(student_id, class_id)`; **không** UNIQUE `course_request_id` | Service phải bảo đảm tối đa một class request cho mỗi course request và `student_id` khớp course request cha |
| `StudentEnrollments` | Chỉ `class_request_id` (UNIQUE) | Thêm `course_request_id`; UNIQUE `(course_request_id, class_request_id)`; **không** UNIQUE `class_request_id` | Service phải ghi `course_request_id` = course request cha của class request và chặn enrollment thứ hai cho cùng request |
| Trạng thái enrollment | Enrolled, Completed | Verified (mặc định), Studying, Completed, Dropped | Khóa lớp tạo `Verified`; xem BR-15 về chỗ ngồi |
| Trạng thái catalog | Courses Active/Retired; offering, lớp Open/Closed | Courses Active/Inactive; offering và lớp Open/Ongoing/Close/Closed | Chỉ `Active`/`Open` cho phép đăng ký mới |
| Kiểu cột | `credit`, `course_code varchar(20)`, `academic_year varchar(9)` | `credits` 0–5, `course_code varchar(10)`, `academic_year INT`, `semester` 1–3 | Dùng tên/kiểu DDL |

Đã chốt ngày 2026-12-08: mọi enrollment, kể cả Dropped và Completed, đều chiếm chỗ (BR-15). Quy trình chuyển sang Studying/Dropped và ngữ nghĩa của offering/lớp Ongoing, Close vẫn là **Proposed**; không tự suy diễn chuyển trạng thái.

## 2. Vai trò, yêu cầu chức năng và quy tắc nghiệp vụ

### 2.1 Vai trò

| Vai trò | Chức năng |
| --- | --- |
| Student | Xem catalog, offering, lớp; chọn/bỏ học phần; chọn/đổi/bỏ lớp; xem lịch, enrollment và điểm của bản thân. |
| Lecturer | Xem học phần tham gia, lớp được phân công, danh sách sinh viên chính thức; nhập điểm cho lớp mình phụ trách. |
| Manager | Quản lý tài khoản/hồ sơ, khoa, học phần, học kỳ, offering, lớp, danh sách giảng viên tham gia học phần, phân công lớp và báo cáo. |

Manager không được tạo, khóa hay xóa request thay Student. Quyền phải được kiểm tra ở backend, không chỉ ẩn nút trên UI.

### 2.2 Yêu cầu chức năng

| ID | Yêu cầu | Ưu tiên |
| --- | --- | --- |
| FR-01 | Đăng nhập bằng email; phân quyền ba vai trò | Must |
| FR-02 | Quản lý tài khoản, hồ sơ và khoa | Must |
| FR-03 | Tra cứu và quản lý catalog học phần | Must |
| FR-04 | Quản lý học kỳ, offering, lớp, sức chứa và lịch | Must |
| FR-05 | Quản lý quan hệ giảng viên tham gia học phần | Must |
| FR-06 | Phân công giảng viên đủ điều kiện vào lớp | Must |
| FR-07 | Student chọn, bỏ chọn học phần. Hệ thống tự khóa khi hết hạn | Must |
| FR-08 | Student chọn/đổi/bỏ chọn lớp trước khi khóa | Must |
| FR-09 | Tự chốt lớp khi hết hạn và tạo enrollment trong transaction | Must |
| FR-10 | Xem lịch học, lịch sử và điểm | Must |
| FR-11 | Lecturer xem roster và cập nhật điểm | Must |
| FR-12 | Báo cáo nhu cầu học phần, chuyển đổi đăng ký, sĩ số và điểm | Must |
| FR-13 | Giao diện minh họa các luồng chính | Should |

### 2.3 Quy ước trạng thái

Miền giá trị theo CHECK trong `03_constraints.sql`. Cột "Ý nghĩa" của các giá trị đánh dấu *(chưa có quy trình)* vẫn là đề xuất.

| Bảng | Trạng thái (DDL) | Ý nghĩa |
| --- | --- | --- |
| Users | Active, Inactive, Locked, Suspended (DDL chấp nhận cả dạng chữ hoa) | Chỉ Active được đăng nhập và thao tác |
| Courses | Active, Inactive | Học phần còn hoặc ngừng sử dụng |
| CourseOfferings | Open, Ongoing, Close, Closed | Chỉ Open nhận lựa chọn/đăng ký mới; các giá trị còn lại *(chưa có quy trình)* đều bị coi là không nhận đăng ký |
| CourseClasses | Open, Ongoing, Close, Closed | Chỉ Open cho chọn/khóa lớp mới; các giá trị còn lại như trên |
| StudentCourseRequests | Selected, Locked | Lựa chọn nháp (`locked_at` NULL) hoặc đã chốt học phần (`locked_at` bắt buộc) |
| StudentClassRequests | Selected, Locked | Lựa chọn nháp (`locked_at` NULL) hoặc đã chốt lớp (`locked_at` bắt buộc) |
| StudentEnrollments | Verified, Studying, Completed, Dropped | Verified = đăng ký chính thức vừa tạo khi khóa lớp; Completed = đã chốt đủ ba trường điểm; Studying, Dropped *(chưa có quy trình chuyển trạng thái)*; Dropped vẫn chiếm chỗ |

Bỏ chọn một request `Selected` là xóa dòng, không có trạng thái Cancelled. Phiên bản demo không hỗ trợ hủy enrollment sau khi khóa; API không tạo `Dropped`. Nếu nhóm cần hủy sau khóa, phải thống nhất lại quy trình mở khóa, xử lý UNIQUE, giải phóng chỗ và bảo toàn lịch sử. Closed không xóa hoặc làm mất hiệu lực enrollment đã tồn tại. Suspended không tự xóa dữ liệu học tập.

### 2.4 Quy tắc nghiệp vụ

#### A. Tài khoản và dữ liệu danh mục

- **BR-01:** `Users.role` phải khớp đúng một hồ sơ trong `Students`, `Lecturers` hoặc `Managers`. PK/FK chung bảo đảm tối đa một hồ sơ trong từng bảng, nhưng không tự bảo đảm tính loại trừ giữa ba bảng. Tạo tài khoản và hồ sơ trong cùng transaction; không đổi role tùy tiện.
- **BR-02:** Email, student_code, lecturer_code, manager_code, course_code và tên khoa là duy nhất theo ERD. Mã sinh viên và mã giảng viên do hệ thống cấp khi tạo tài khoản và không được sửa sau khi cấp. `Users.status` quyết định khả năng đăng nhập và thao tác. `Students.status` (Undergraduate/Graduate/Postgraduate) chỉ là thông tin hồ sơ, không dùng để phân quyền.
- **BR-03:** `Courses` là danh mục học phần; `CourseOfferings` là một học phần được mở trong một học kỳ; `CourseClasses` là lớp cụ thể thuộc offering. DDL bảo đảm UNIQUE (academic_year, semester), (course_id, term_id) và class_code toàn bảng.
- **BR-04:** Chỉ cho tạo offering mới cho course Active. Student chỉ tạo lựa chọn mới với course Active, offering Open; lớp phải Open khi chọn/khóa. Không xóa cứng dữ liệu có tham chiếu; dùng trạng thái nếu bảng có hỗ trợ, hoặc từ chối thao tác xóa.

#### B. Giảng viên tham gia học phần và phân công lớp

- **BR-05:** `LecturersCourseParticipations` biểu diễn danh sách giảng viên tham gia/đủ điều kiện giảng dạy một course, độc lập với học kỳ. DDL có UNIQUE `(lecturer_id, course_id)`; không bắt buộc cùng khoa vì ERD không quy định.
- **BR-06:** Manager chỉ phân công Lecturer có tài khoản Active và có participation cho course của offering chứa lớp. Đường kiểm tra: `CourseClasses → CourseOfferings → Courses → LecturersCourseParticipations`. Theo DDL, `CourseClasses.lecturer_id` NOT NULL: lớp luôn được phân công khi tạo và chỉ có thể đổi sang Lecturer hợp lệ khác, không bỏ phân công.
- **BR-07:** Không xóa participation nếu còn lớp tham chiếu giảng viên đó cho cùng course (đề xuất bảo toàn tính nhất quán); không đổi giảng viên của lớp đã có enrollment trong phạm vi demo. Lecturer chỉ được xem roster/cập nhật điểm nếu `CourseClasses.lecturer_id` bằng ID tài khoản của mình, không phải chỉ vì có participation.
- **BR-08:** Participation không có status, term_id, thời điểm gửi hay người duyệt. Không được diễn giải bảng này như lịch sử phê duyệt nguyện vọng. Trong demo, Manager quản lý danh sách participation; nếu Lecturer tự đăng ký tham gia, cần chốt quyền và quy trình riêng. Nếu cần duyệt/từ chối hoặc theo dõi theo kỳ, schema hiện tại chưa đủ.

#### C. Giai đoạn 1 — chọn học phần

- **BR-09:** Student tạo `StudentCourseRequests(student_id, offering_id, status, selected_at, locked_at)`. `student_id` tham chiếu `Students.id` (= `Users.id`), lấy từ danh tính đăng nhập. DDL có UNIQUE `(student_id, offering_id)` để ngăn chọn trùng một học phần mở.
- **BR-10:** Request mới có status Selected, selected_at do server sinh (`SYSUTCDATETIME()`), locked_at NULL. DDL bắt buộc `selected_at` NOT NULL và CHECK: Selected ⇔ `locked_at` NULL; Locked ⇔ `locked_at` NOT NULL và `locked_at >= selected_at`. Khi khóa phải đổi status và ghi locked_at trong cùng một câu UPDATE. Student được xóa lựa chọn khi Selected; khi Locked không sửa/xóa. Khóa danh sách theo term trong một transaction: chỉ khóa các request Selected của chính Student thuộc kỳ đó, kiểm tra lại course/offering hợp lệ. Không khóa các kỳ khác.
- **BR-11:** Manager đặt tối đa một kỳ hiện tại qua sp_SetCurrentTerm. Student chỉ ghi vào kỳ is_current=1 khi start ≤ SYSUTCDATETIME() < end trong cửa sổ tương ứng. Cặp NULL là đóng. Lấy khóa và đọc lại điều kiện trong transaction. Áp dụng BR-04 theo phase. Hết hạn trả 409 REGISTRATION_CLOSED khi Student chọn, đổi, bỏ. FastAPI quét kỳ hiện tại khi khởi động và mỗi 10 giây. Đến course_reg_end, hệ thống tự chốt theo Student và kỳ. Đến class_reg_end, xét lớp theo selected_at rồi id tăng dần, hết chỗ giữ Selected. Cặp NULL không kích hoạt tự chốt. Không tự mở lại course/offering/lớp. Gọi lại khóa đã hoàn tất chỉ đọc kết quả cũ. Khóa các request hiện có không khóa toàn bộ giai đoạn của Student.
- **BR-11, giới hạn tín chỉ:** Tổng credits của Selected và Locked cùng Student/term không vượt 25. Dùng dbo.fn_StudentTermCredits(@student_id,@term_id) dưới khóa Students (UPDLOCK, HOLDLOCK), cộng thêm môn sắp chọn đúng một lần. Vượt trả 409 CREDIT_LIMIT_EXCEEDED. Kiểm tra lại khi khóa theo kỳ. Trí phụ trách enforcement và test hai connection.

#### D. Giai đoạn 2 — chọn lớp và enrollment

- **BR-12:** Chỉ tạo `StudentClassRequests` nếu course request thuộc Student đang đăng nhập và đã Locked. `class_id` phải trỏ đến lớp có cùng `offering_id` với course request. Mỗi lựa chọn học phần có tối đa một lựa chọn lớp tại một thời điểm. DDL **không** có UNIQUE trên `course_request_id` (chỉ có UNIQUE `(student_id, class_id)`), nên service phải khóa course request cha (`UPDLOCK, HOLDLOCK`) rồi kiểm tra không tồn tại class request khác trước khi INSERT. Cột dư `StudentClassRequests.student_id` phải bằng `StudentCourseRequests.student_id` của cha; dữ liệu lệch là lỗi toàn vẹn (500 DATA_INTEGRITY_ERROR), không tự sửa.
- **BR-13:** Class request mới có trạng thái Selected. Trước khi khóa, Student có thể đổi class_id (cập nhật selected_at) hoặc xóa request. Kiểm tra lớp Open, offering Open, course Active và còn chỗ tại thời điểm chọn. Kiểm tra lúc chọn chỉ mang tính sơ bộ, không giữ chỗ.
- **BR-14:** Khóa class request là thao tác xác nhận đăng ký. Trong một transaction: kiểm tra quyền, trạng thái course request, class request, quan hệ offering, trạng thái mở và sức chứa; cập nhật class request thành Locked và locked_at; tạo đúng một `StudentEnrollments(course_request_id, class_request_id)` với status Verified và điểm NULL, trong đó `course_request_id` là course request cha của class request. Nếu bất kỳ bước nào thất bại, rollback toàn bộ. Không cho sửa/xóa class request đã Locked. DDL chỉ có UNIQUE `(course_request_id, class_request_id)`, nên trước khi INSERT service phải kiểm tra không có enrollment nào khớp một trong hai khóa (`course_request_id = ? OR class_request_id = ?`).
- **BR-15:** Enrollment chính thức được dùng để tính sĩ số, không dùng số class request Selected. Sĩ số tính **mọi** enrollment của lớp (Verified, Studying, Completed, Dropped): Completed và Dropped đều không giải phóng chỗ (quyết định nhóm 2026-12-08). `remaining_seats = capacity - enrolled_count`. Không lưu enrolled_count dư thừa. Lớp đầy trả 409 CLASS_FULL.
- **BR-16:** Không cho Manager giảm capacity xuống dưới số enrollment chính thức. Khi lớp có bất kỳ enrollment nào, kể cả Dropped, không được đổi day_of_week, start_time hoặc end_time (409 RESOURCE_IN_USE). Khi class đã có request, không chuyển lớp sang offering khác; khi offering đã có lớp/request, không đổi course hoặc term. Các thao tác thay đổi liên quan phải tuân thủ cùng cơ chế transaction như đăng ký.
- **BR-17:** Khi chọn/đổi lớp, chặn trùng lịch với lớp Selected khác hoặc enrollment chưa Dropped trong cùng kỳ. Bỏ qua lựa chọn đang đổi. Khi chốt kiểm tra lại với enrollment chưa Dropped. Điều kiện là cùng day_of_week và `new.start_time < old.end_time AND old.start_time < new.end_time`; không coi hai ca nối tiếp là trùng. DDL bắt buộc lịch NOT NULL nên mọi lớp đã đủ thông tin lịch. Schema chỉ lưu một buổi/tuần cho mỗi lớp, không mô tả lịch nhiều buổi hoặc ngoại lệ theo ngày.

#### E. Điểm và lịch sử học tập

- **BR-18:** Lecturer được phân công chỉ cập nhật điểm của enrollment thuộc lớp mình. `progress_score` và `final_score` nếu có nằm trong [0,10]; NULL nghĩa là chưa có điểm, không phải 0.
- **BR-19:** Manager chỉ đặt progress_weight và final_weight khi tạo học phần. DDL bắt buộc cả hai và không có DEFAULT. Khi tạo mới, API điền 0.50 và 0.50 nếu bỏ qua cả hai, trả 422 nếu chỉ truyền một trọng số. Service và trigger set-based chặn thay đổi ngay sau khi tạo, kể cả khi chưa có điểm hoặc không có kỳ hiện tại (409 RESOURCE_IN_USE). Muốn đổi tỷ lệ phải xóa và tạo lại học phần. Chỉ được xóa nếu chưa có tham chiếu. Điểm tổng = progress_score × progress_weight + final_score × final_weight. Thiếu một thành phần thì letter_grade=NULL. Xét các ngưỡng giảm dần trên điểm chưa làm tròn, 9.5 → A+, 8.5 → A, 8 → B+, 7 → B, 6.5 → C+, 5.5 → C, 5 → D+, 4 → D, dưới 4 → F. Khánh phụ trách scalar functions và trigger AFTER INSERT, UPDATE set-based. Không nhận letter_grade từ client. Lưu điểm trước khi Complete vì CK_StudentEnrollments_Completed chạy trước AFTER. Chỉ chốt khi đủ ba trường, không sửa điểm Completed.
- **BR-20:** Lịch học, roster, lịch sử và báo cáo điểm lấy từ enrollment chính thức qua class request, course request, class, offering, course, term và hồ sơ. `StudentEnrollments` không có enrolled_at; nếu cần thời điểm xác nhận đăng ký, dùng `StudentClassRequests.locked_at` theo BR-14. Không dùng selected_at thay cho thời điểm đăng ký thành công.

## 3. Kiến trúc và luồng xử lý

```mermaid
flowchart TD
    U[Student / Lecturer / Manager] --> FE[HTML / CSS / JavaScript / Bootstrap]
    FE -->|HTTP + JSON| API[FastAPI REST API]
    API --> AUTH[Authentication and authorization]
    AUTH --> SVC[Business rules and transactions]
    SVC --> DAL[pyodbc]
    DAL --> DB[(SQL Server)]
    SSMS[SSMS: schema, seed, SQL queries, tests] --- DB
```

### 3.1 Đăng ký hai giai đoạn

```mermaid
flowchart TD
    A[Manager creates term, offering and classes] --> B[Student selects offering]
    B --> C[StudentCourseRequests: Selected]
    C --> D[System confirms courses at course deadline]
    D --> E[StudentCourseRequests: Locked]
    E --> F[Select a class of the same offering]
    F --> G[StudentClassRequests: Selected]
    G -->|Change class| G
    G --> H[System processes selections at class deadline]
    H --> I{Valid and seats available?}
    I -->|No| J[Rollback; request stays Selected]
    I -->|Yes| K[Class request Locked + Enrollment Verified]
    K --> L[Schedule, roster, grades]
```

Khóa lớp và tạo enrollment là một đơn vị transaction, không phải hai API độc lập do frontend gọi nối tiếp. Student không có API tạo enrollment trực tiếp.

### 3.2 Phân công giảng viên

1. Manager thêm Lecturer vào `LecturersCourseParticipations` cho một course.
2. Manager xem lớp thuộc offering của course và danh sách Lecturer đủ điều kiện.
3. Manager phân công bằng cách cập nhật `CourseClasses.lecturer_id` sau khi kiểm tra participation.
4. Lecturer xem lớp được giao, roster từ enrollment, cập nhật điểm và hoàn tất kết quả học tập.

### 3.3 Transaction chống đăng ký vượt sức chứa

SQL Server cần serialize các thao tác ảnh hưởng sức chứa của cùng lớp. Chỉ `BEGIN TRAN` và `COUNT` thông thường ở READ COMMITTED là chưa đủ.

Đề xuất sử dụng stored procedure hoặc backend transaction trên cùng connection:

1. Khóa dòng Student (`UPDLOCK, HOLDLOCK`) nếu áp dụng kiểm tra trùng lịch giữa nhiều lớp; mọi thao tác khóa lớp của Student dùng cùng quy ước.
2. Khóa và đọc lại course request, class request, course/offering và class cần kiểm tra. Dùng `UPDLOCK, HOLDLOCK` trên dòng `CourseClasses` để serialize đăng ký của cùng lớp; thống nhất thứ tự lấy khóa giữa các luồng cập nhật.
3. Kiểm tra quyền, trạng thái và các điều kiện BR-12–BR-17. Tính sĩ số từ mọi enrollment (kể cả Dropped) qua `StudentClassRequests.class_id` sau khi đã lấy khóa lớp.
4. Nếu hết chỗ, rollback và trả 409 CLASS_FULL. Nếu hợp lệ, cập nhật class request và INSERT enrollment, sau đó commit.
5. Mọi luồng sửa sức chứa hoặc làm thay đổi điều kiện đăng ký phải phối hợp khóa tương ứng; không cho client ghi thẳng vào bảng. Xử lý deadlock bằng rollback và retry giới hạn ở backend.

UNIQUE `(course_request_id, class_request_id)` của enrollment chỉ là lớp bảo vệ cuối một phần cho đăng ký trùng (không chặn hai enrollment cùng `class_request_id` nhưng khác `course_request_id`); kiểm tra trong transaction ở BR-14 là bắt buộc, và không khóa nào thay thế được khóa sức chứa. API lock lặp lại với class request đã Locked và có enrollment trả về enrollment hiện có (idempotent), không tạo bản ghi mới.

## 4. Database schema — 13 bảng

Mục này mô tả DDL hiện hành trong `database/script/` theo quyết định ở mục 1.5. Ảnh ERD (`design/Relational database.png`) là thiết kế logic ban đầu; khi khác nhau, DDL là chuẩn.

### 4.1 Danh sách bảng và khóa

| # | Bảng | PK | FK chính | Mục đích |
| --- | --- | --- | --- | --- |
| 1 | Users | id | — | Tài khoản và thông tin cá nhân |
| 2 | Students | id (= Users.id) | Users, Departments | Hồ sơ sinh viên |
| 3 | Lecturers | id (= Users.id) | Users, Departments | Hồ sơ giảng viên |
| 4 | Managers | id (= Users.id) | Users | Hồ sơ quản lý |
| 5 | Departments | id | — | Khoa/viện |
| 6 | Courses | id | Departments | Catalog học phần |
| 7 | Terms | id | — | Năm học và học kỳ |
| 8 | CourseOfferings | id | Courses, Terms | Học phần mở theo kỳ |
| 9 | CourseClasses | id | CourseOfferings, Lecturers | Lớp cụ thể, lịch và sức chứa |
| 10 | LecturersCourseParticipations | id | Lecturers, Courses | Quan hệ N-N giảng viên–học phần |
| 11 | StudentCourseRequests | id | Students, CourseOfferings | Lựa chọn học phần |
| 12 | StudentClassRequests | id | StudentCourseRequests, Students, CourseClasses | Lựa chọn lớp và khóa lớp |
| 13 | StudentEnrollments | id | StudentCourseRequests, StudentClassRequests | Đăng ký chính thức và điểm |

Các quan hệ 1–1 về nghiệp vụ thực chất là 1–0..1 từ bản ghi cha: user có thể chưa có hồ sơ trong lúc tạo; course request có thể chưa có class request; class request có thể chưa có enrollment. FK NOT NULL bảo đảm bản ghi con luôn có cha. DDL hiện hành **không** có UNIQUE đơn trên `StudentClassRequests.course_request_id` và `StudentEnrollments.class_request_id`, nên giới hạn "tối đa một con" do service bảo đảm (BR-12, BR-14).

### 4.2 DBML theo DDL hiện hành

DBML dưới đây phản ánh `02_tables.sql`. CHECK nằm ở mục 4.3, index ở mục 4.4.

```dbml
Project CourseEnrollmentManagement {
  database_type: 'SQL Server'
}

Table Departments {
  id int [pk, increment]
  name nvarchar(150) [not null, unique]
  email varchar(255) [note: 'unique khi không NULL (filtered index)']
}

Table Users {
  id int [pk, increment]
  email varchar(255) [not null, unique]
  password_hash varchar(255) [not null]
  full_name nvarchar(150) [not null]
  dob date
  gender varchar(20)
  role varchar(20) [not null]
  status varchar(20) [not null, default: 'Active']
}

Table Managers {
  id int [pk, ref: - Users.id, note: 'ON DELETE CASCADE']
  manager_code varchar(20) [not null, unique]
}

Table Lecturers {
  id int [pk, ref: - Users.id, note: 'ON DELETE CASCADE']
  lecturer_code varchar(20) [not null, unique]
  department_id int [ref: > Departments.id, note: 'ON DELETE SET NULL']
}

Table Students {
  id int [pk, ref: - Users.id, note: 'ON DELETE CASCADE']
  student_code varchar(20) [not null, unique]
  department_id int [ref: > Departments.id, note: 'ON DELETE SET NULL']
  admission_year int
  status varchar(20) [not null, default: 'Undergraduate']
}

Table Terms {
  id int [pk, increment]
  academic_year int [not null]
  semester int [not null]
  is_current bit [not null, default: 0, note: 'unique khi bằng 1']
  course_reg_start datetime2
  course_reg_end datetime2
  class_reg_start datetime2
  class_reg_end datetime2
  indexes { (academic_year, semester) [unique] }
}

Table Courses {
  id int [pk, increment]
  course_code varchar(10) [not null, unique]
  title nvarchar(255) [not null]
  description nvarchar(max)
  credits int [not null]
  progress_weight decimal(3,2) [not null]
  final_weight decimal(3,2) [not null]
  department_id int [not null, ref: > Departments.id]
  status varchar(20) [not null, default: 'Active']
}

Table CourseOfferings {
  id int [pk, increment]
  course_id int [not null, ref: > Courses.id]
  term_id int [not null, ref: > Terms.id]
  status varchar(20) [not null, default: 'Open']
  indexes { (course_id, term_id) [unique] }
}

Table CourseClasses {
  id int [pk, increment]
  offering_id int [not null, ref: > CourseOfferings.id]
  class_code varchar(20) [not null, unique]
  lecturer_id int [not null, ref: > Lecturers.id]
  room varchar(50) [not null]
  day_of_week int [not null]
  start_time time [not null]
  end_time time [not null]
  capacity int [not null]
  status varchar(20) [not null, default: 'Open']
}

Table LecturersCourseParticipations {
  id int [pk, increment]
  lecturer_id int [not null, ref: > Lecturers.id]
  course_id int [not null, ref: > Courses.id]
  indexes { (lecturer_id, course_id) [unique] }
}

Table StudentCourseRequests {
  id int [pk, increment]
  student_id int [not null, ref: > Students.id]
  offering_id int [not null, ref: > CourseOfferings.id]
  status varchar(20) [not null, default: 'Selected']
  selected_at datetime2 [not null]
  locked_at datetime2
  indexes { (student_id, offering_id) [unique] }
}

Table StudentClassRequests {
  id int [pk, increment]
  course_request_id int [not null, ref: > StudentCourseRequests.id]
  student_id int [not null, ref: > Students.id, note: 'dư thừa; phải bằng student_id của course request cha']
  class_id int [not null, ref: > CourseClasses.id]
  status varchar(20) [not null, default: 'Selected']
  selected_at datetime2 [not null]
  locked_at datetime2
  indexes { (student_id, class_id) [unique] }
}

Table StudentEnrollments {
  id int [pk, increment]
  course_request_id int [not null, ref: > StudentCourseRequests.id, note: 'dư thừa; phải bằng course request cha của class request']
  class_request_id int [not null, ref: > StudentClassRequests.id]
  status varchar(20) [not null, default: 'Verified']
  progress_score decimal(5,2)
  final_score decimal(5,2)
  letter_grade varchar(5)
  indexes { (course_request_id, class_request_id) [unique] }
}
```

FK không ghi chú dùng NO ACTION. CASCADE chỉ có trên FK hồ sơ → Users; FK từ request/enrollment tới Students vẫn là NO ACTION nên không xóa được tài khoản Student đã có request. Không tự thêm cascade mới.

### 4.3 Ràng buộc trong DDL hiện hành

| Nhóm | Ràng buộc trong `03_constraints.sql` |
| --- | --- |
| Danh mục | Tên khoa, mã hồ sơ, full_name, password_hash không rỗng; email đúng dạng cơ bản; `Courses.credits` 0–5; `Courses.status` Active/Inactive; `Terms.academic_year > 0`, `semester` 1–3 |
| Terms | is_current mặc định 0. Mỗi cặp start/end cùng NULL hoặc cùng có giá trị và end > start. Hai cửa sổ độc lập, có thể giao nhau. |
| Courses | Hai trọng số DECIMAL(3,2) thuộc [0,1], tổng đúng 1.00, không có DEFAULT. |
| Tài khoản | `Users.role` ∈ Manager/Lecturer/Student, `Users.status` ∈ Active/Inactive/Locked/Suspended, `gender` ∈ Male/Female/Other (đều chấp nhận dạng chữ hoa); `dob` từ 1930-01-01 và đủ 16 tuổi; `Students.admission_year` 1956–năm hiện tại; `Students.status` ∈ Undergraduate/Graduate/Postgraduate |
| Offering, lớp | Status ∈ Open/Ongoing/Close/Closed; `day_of_week` 1–7 (1 = thứ Hai); `end_time > start_time`; `capacity` 1–800 |
| Request (cả hai bảng) | Status ∈ Selected/Locked; `(status = 'Selected' AND locked_at IS NULL) OR (status = 'Locked' AND locked_at IS NOT NULL AND locked_at >= selected_at)` |
| Enrollment | Status ∈ Verified/Studying/Completed/Dropped; `progress_score`, `final_score` NULL hoặc trong [0,10]; `letter_grade` NULL hoặc ∈ A+, A, B+, B, C+, C, D+, D, F; Completed bắt buộc đủ ba trường điểm |
| DEFAULT | Users Active; Students Undergraduate; Courses Active; offering/lớp Open; hai request Selected; enrollment Verified. `selected_at` không có DEFAULT: câu INSERT phải ghi `SYSUTCDATETIME()` |

Những quy tắc DDL **không** kiểm tra được, phải kiểm tra trong service/transaction:

- Role khớp đúng một hồ sơ (BR-01).
- Phân công chỉ cho Lecturer Active có participation của course (BR-06).
- Tối đa một class request cho mỗi course request; `StudentClassRequests.student_id` khớp cha; lớp cùng offering với course request (BR-12).
- Tối đa một enrollment cho mỗi class request; `StudentEnrollments.course_request_id` khớp cha của class request; class request Locked ⇔ có enrollment (BR-14).
- Sức chứa và trùng lịch (BR-15–17).

### 4.4 Index và đường JOIN quan trọng

`04_indexes.sql` hiện có: filtered unique `Departments(email)`; `Students(department_id)`, `Students(admission_year)`, `Lecturers(department_id)`, `Users(role, status)`, `Users(full_name)`; `Courses(department_id)`; `CourseOfferings(course_id, term_id)`; `CourseClasses(offering_id)`; `LecturersCourseParticipations(course_id)`; `StudentCourseRequests(student_id, offering_id)`; `StudentClassRequests(student_id, class_id)`; `StudentEnrollments(status)`. Đã bổ sung UX_Terms_Current WHERE is_current=1 và covering index cho offering theo kỳ, lớp theo giảng viên, request theo offering, class request theo course request/lớp, enrollment theo class request. Xem chi tiết INCLUDE trong script 04.

Đường JOIN trung tâm:

```text
StudentEnrollments.class_request_id -> StudentClassRequests.id
    StudentClassRequests.course_request_id -> StudentCourseRequests.id
        StudentCourseRequests.student_id -> Students.id -> Users.id
        StudentCourseRequests.offering_id -> CourseOfferings.id
    StudentClassRequests.class_id -> CourseClasses.id
        CourseClasses.offering_id -> CourseOfferings.id -> Courses.id / Terms.id
        CourseClasses.lecturer_id -> Lecturers.id -> Users.id
```

Ưu tiên JOIN theo chuỗi trên; dùng các cột dư `StudentClassRequests.student_id` và `StudentEnrollments.course_request_id` để lọc hoặc kiểm tra nhất quán, không thay cho chuỗi FK khi lấy dữ liệu nhánh lớp. Hai cột dư và hai nhánh offering phải nhất quán; Q25 kiểm tra các điểm này. Không lưu tên khoa, tên giảng viên hoặc sĩ số lặp lại ở các bảng khác.

## 5. Truy vấn SQL cho báo cáo và demo

Ưu tiên các truy vấn phục vụ chức năng thực tế, đồng thời thể hiện đa dạng kỹ thuật SQL. Tất cả truy vấn lọc theo đúng term khi cần; ID trong SQL lấy từ tham số, không nối chuỗi từ input. Quy ước: sĩ số/chỗ đã dùng và số đăng ký đã chuyển đổi = mọi enrollment (kể cả Dropped, theo BR-15); đăng ký còn hiệu lực (lịch học, roster) = enrollment Verified, Studying hoặc Completed; nhu cầu đã chốt = course request Locked; lựa chọn lớp nháp = class request Selected.

| ID | Bài toán / kết quả cần trả | Kỹ thuật SQL | Ưu tiên |
| --- | --- | --- | --- |
| Q01 | Danh sách Student: id (= Users.id), mã, tên, email, khoa (kể cả chưa có khoa) | INNER/LEFT JOIN | Core |
| Q02 | Catalog Active, tìm theo mã/tên và khoa | JOIN, LIKE, WHERE | Core |
| Q03 | Offering theo học kỳ, mã/tên course, số lớp | LEFT JOIN, GROUP BY | Core |
| Q04 | Lớp của một offering, giảng viên (có thể NULL), lịch và sức chứa | LEFT JOIN | Core |
| Q05 | Danh sách Lecturer tham gia một course; chỉ người Active đủ điều kiện phân công | JOIN qua participation | Core |
| Q06 | Giảng viên tham gia course nhưng chưa được phân công lớp của course trong một kỳ | NOT EXISTS | Core |
| Q07 | Course request của Student kèm lớp nháp/đã khóa và enrollment nếu có | LEFT JOIN liên tiếp | Core |
| Q08 | Lịch học chính thức của Student trong term | JOIN nhiều bảng, ORDER BY | Core |
| Q09 | Roster lớp: mã, tên, email, trạng thái enrollment, điểm | JOIN nhiều bảng | Core |
| Q10 | Sĩ số và chỗ còn lại theo lớp, gồm lớp trống | LEFT JOIN, COUNT, GROUP BY | Core |
| Q11 | Lớp đầy hoặc còn dưới N chỗ | GROUP BY, HAVING | Core |
| Q12 | Nhu cầu học phần theo offering: số Student đã chọn, đã khóa, có enrollment | Conditional aggregate, LEFT JOIN | Core |
| Q13 | Course request Locked nhưng chưa chọn lớp | NOT EXISTS | Core |
| Q14 | Class request Selected nhưng chưa có enrollment | NOT EXISTS | Core |
| Q15 | Student chưa chọn học phần nào trong kỳ | Correlated NOT EXISTS | Core |
| Q16 | Tổng học phần và tổng tín chỉ đã đăng ký của mỗi Student trong kỳ | JOIN, GROUP BY, SUM | Core |
| Q17 | Lịch sử học tập: course, term, lớp, progress_score, final_score, letter_grade | Multi-table JOIN | Core |
| Q18 | Điểm cuối kỳ trung bình theo lớp, số đã/chưa có điểm | AVG, COUNT, CASE | Core |
| Q19 | Xếp hạng Student theo trung bình final_score có trọng số tín chỉ trong kỳ (không gọi là GPA) | CTE, DENSE_RANK | Advanced |
| Q20 | Top học phần có nhu cầu khóa cao nhất theo kỳ, kể cả đồng hạng | CTE, DENSE_RANK | Advanced |
| Q21 | Tổng lớp, sức chứa, enrollment và tỷ lệ lấp đầy theo khoa/kỳ | Pre-aggregation, GROUP BY | Advanced |
| Q22 | Số lớp mỗi Lecturer phụ trách theo kỳ, kể cả người chưa có lớp | LEFT JOIN, GROUP BY | Advanced |
| Q23 | Tìm lịch bị trùng của Student trong kỳ | Self JOIN, điều kiện giao khoảng thời gian | Advanced |
| Q24 | So sánh enrollment của course giữa các kỳ | CTE, LAG | Advanced |
| Q25 | Kiểm tra dữ liệu sai: class khác offering, enrollment không có class request Locked, lớp phân công sai participation hoặc vượt capacity | EXISTS, NOT EXISTS, UNION ALL | Integrity |
| Q26 | Khóa lớp: cập nhật request, kiểm tra capacity, insert enrollment hoặc rollback | Transaction, locking | Integrity |

### 5.1 Một số query mẫu trọng tâm (T-SQL)

Các đoạn SQL là mẫu viết theo tên bảng/cột của DDL hiện hành (mục 4), chưa được chạy như bộ test chính thức; khi đưa vào `database/` cần chạy và ghi kết quả kỳ vọng. Các tham số `@term_id`, `@student_id`, `@class_id`, `@course_id` được cung cấp bởi service hoặc khai báo khi chạy SSMS.

**Q05 — Giảng viên đủ điều kiện phân công cho course**

```sql
SELECT l.id AS lecturer_id, l.lecturer_code, u.full_name
FROM LecturersCourseParticipations p
JOIN Lecturers l ON l.id = p.lecturer_id
JOIN Users u ON u.id = l.id
WHERE p.course_id = @course_id AND u.status = 'Active'
ORDER BY u.full_name;
```

**Q07 — Tiến độ đăng ký của một Student theo học kỳ**

```sql
SELECT cr.id AS course_request_id, c.course_code, c.title,
       cr.status AS course_request_status, cr.locked_at AS course_locked_at,
       xr.id AS class_request_id, cl.class_code,
       xr.status AS class_request_status, e.id AS enrollment_id,
       e.status AS enrollment_status
FROM StudentCourseRequests cr
JOIN CourseOfferings o ON o.id = cr.offering_id
JOIN Courses c ON c.id = o.course_id
LEFT JOIN StudentClassRequests xr ON xr.course_request_id = cr.id
LEFT JOIN CourseClasses cl ON cl.id = xr.class_id
LEFT JOIN StudentEnrollments e ON e.class_request_id = xr.id
WHERE cr.student_id = @student_id AND o.term_id = @term_id;
```

**Q08 — Lịch học chính thức**

```sql
SELECT e.id AS enrollment_id, c.course_code, c.title,
       cl.id AS class_id, cl.class_code, cl.room, cl.day_of_week,
       cl.start_time, cl.end_time, u.full_name AS lecturer_name
FROM StudentEnrollments e
JOIN StudentClassRequests xr ON xr.id = e.class_request_id
JOIN StudentCourseRequests cr ON cr.id = xr.course_request_id
JOIN CourseClasses cl ON cl.id = xr.class_id
JOIN CourseOfferings o ON o.id = cl.offering_id
JOIN Courses c ON c.id = o.course_id
JOIN Lecturers l ON l.id = cl.lecturer_id
JOIN Users u ON u.id = l.id
WHERE cr.student_id = @student_id AND o.term_id = @term_id
  AND e.status IN ('Verified', 'Studying', 'Completed')
ORDER BY cl.day_of_week, cl.start_time;
```

**Q10 — Sĩ số, chỗ còn lại, kể cả lớp trống**

```sql
SELECT cl.id AS class_id, cl.class_code, cl.capacity,
       COUNT(e.id) AS enrolled_count,
       cl.capacity - COUNT(e.id) AS remaining_seats
FROM CourseClasses cl
JOIN CourseOfferings o ON o.id = cl.offering_id
LEFT JOIN StudentClassRequests xr ON xr.class_id = cl.id
LEFT JOIN StudentEnrollments e ON e.class_request_id = xr.id
WHERE o.term_id = @term_id
GROUP BY cl.id, cl.class_code, cl.capacity;
```

Dùng `COUNT(e.id)` thay vì `COUNT(*)` để lớp trống có sĩ số 0. Mọi trạng thái enrollment đều chiếm chỗ (BR-15), nên không lọc status; nếu cần lọc theo trạng thái khác, đặt điều kiện trong ON để không làm mất lớp trống. Q11 có thể thêm `HAVING cl.capacity - COUNT(e.id) < @threshold`.

**Q12 — Nhu cầu và tỷ lệ chuyển đổi theo offering**

```sql
SELECT o.id AS offering_id, c.course_code, c.title,
       COUNT(cr.id) AS total_course_requests,
       COUNT(CASE WHEN cr.status = 'Locked' THEN 1 END) AS locked_requests,
       COUNT(e.id) AS enrolled_count,
       CAST(100.0 * COUNT(e.id) /
          NULLIF(COUNT(CASE WHEN cr.status = 'Locked' THEN 1 END), 0)
          AS decimal(5,2)) AS conversion_percent
FROM CourseOfferings o
JOIN Courses c ON c.id = o.course_id
LEFT JOIN StudentCourseRequests cr ON cr.offering_id = o.id
LEFT JOIN StudentClassRequests xr ON xr.course_request_id = cr.id
LEFT JOIN StudentEnrollments e ON e.class_request_id = xr.id
WHERE o.term_id = @term_id
GROUP BY o.id, c.course_code, c.title;
```

Tỷ lệ NULL khi chưa có course request Locked. Query không nhân dòng chỉ khi mỗi course request có tối đa một class request và mỗi class request có tối đa một enrollment. DDL hiện hành không bảo đảm hai điều này bằng UNIQUE (mục 4.1), nên service phải giữ quy tắc BR-12/BR-14 và Q25 phải trả 0 dòng cho các trường hợp vi phạm. Không JOIN thêm tất cả lớp của offering vào query này vì dễ nhân bản request.

**Q13 — Đã khóa học phần nhưng chưa chọn lớp**

```sql
SELECT cr.id AS course_request_id, cr.student_id, c.course_code
FROM StudentCourseRequests cr
JOIN CourseOfferings o ON o.id = cr.offering_id
JOIN Courses c ON c.id = o.course_id
WHERE cr.status = 'Locked' AND o.term_id = @term_id
  AND NOT EXISTS (
      SELECT 1 FROM StudentClassRequests xr
      WHERE xr.course_request_id = cr.id
  );
```

**Q19 — Xếp hạng theo trung bình final_score có trọng số tín chỉ**

```sql
WITH Scores AS (
    SELECT cr.student_id,
           CAST(SUM(e.final_score * c.credits) /
                NULLIF(SUM(c.credits), 0) AS decimal(9,4)) AS weighted_score
    FROM StudentEnrollments e
    JOIN StudentClassRequests xr ON xr.id = e.class_request_id
    JOIN StudentCourseRequests cr ON cr.id = xr.course_request_id
    JOIN CourseClasses cl ON cl.id = xr.class_id
    JOIN CourseOfferings o ON o.id = cl.offering_id
    JOIN Courses c ON c.id = o.course_id
    WHERE o.term_id = @term_id AND e.status = 'Completed'
      AND e.final_score IS NOT NULL
    GROUP BY cr.student_id
)
SELECT s.student_id, u.full_name, s.weighted_score,
       DENSE_RANK() OVER (ORDER BY s.weighted_score DESC) AS score_rank
FROM Scores s JOIN Users u ON u.id = s.student_id
ORDER BY score_rank, s.student_id;
```

Chỉ minh họa kỹ thuật window function; không phải GPA chính thức hoặc điểm tổng kết học phần. Công thức điểm chữ của học phần theo BR-19 dùng trọng số riêng của môn.

**Q25 — Phát hiện class request sai offering**

```sql
SELECT xr.id AS class_request_id, cr.offering_id AS requested_offering_id,
       cl.offering_id AS actual_offering_id
FROM StudentClassRequests xr
JOIN StudentCourseRequests cr ON cr.id = xr.course_request_id
JOIN CourseClasses cl ON cl.id = xr.class_id
WHERE cr.offering_id <> cl.offering_id;
```

Kết quả kỳ vọng là 0 dòng. Viết các truy vấn tương tự cho enrollment sai trạng thái, assignment không có participation và capacity bị vượt. Với DDL hiện hành, bổ sung các kiểm tra: nhiều class request cho một course request; nhiều enrollment cho một class request; `StudentClassRequests.student_id` khác course request cha; `StudentEnrollments.course_request_id` khác course request cha của class request; class request thuộc course request chưa Locked; class request Locked không có enrollment hoặc enrollment thuộc class request chưa Locked.

### 5.2 Kịch bản demo đề xuất

1. Manager mở course trong term, thêm participation và phân công Lecturer ngay khi tạo từng lớp. Demo Q03–Q06; thử phân công người không tham gia course và nhận lỗi.
2. Student chọn offering. Hết hạn học phần, hệ thống tự chốt danh sách theo kỳ. Demo Q07, Q12 và Q13; thử chọn lớp khi course request chưa Locked.
3. Student chọn lớp, đổi lớp trước khi khóa; số chỗ còn lại chưa thay đổi. Sau khi hệ thống tự chốt lớp thành công, demo Q08–Q11, Q14 và Q16.
4. Hai Student chọn cùng lớp còn một chỗ. Hết hạn, request hợp lệ có selected_at sớm hơn được chốt trước, nếu bằng nhau ưu tiên id nhỏ hơn. Request còn lại vẫn Selected và không có enrollment.
5. Lecturer xem roster, nhập điểm và hoàn tất enrollment; demo Q17–Q19. Thử Lecturer khác sửa điểm và bị từ chối.
6. Manager xem dashboard nhu cầu, tỷ lệ chuyển đổi, sức chứa và các báo cáo nâng cao Q20–Q25.

## 6. REST API và API contract

> Bảng dưới mô tả contract mục tiêu. OpenAPI đã có Lecturer catalog, danh sách lớp của giảng viên, roster, nhập và hoàn tất điểm. GET /student-enrollments/me hiện có là route legacy, khác với /student/history.

### 6.1 Quy ước chung

- Base path: `/api/v1`. JSON, UTF-8, HTTP methods theo REST; tài liệu Swagger/OpenAPI do FastAPI sinh.
- Login bằng email/password; ví dụ dùng bearer access token. Backend lấy user_id và role từ danh tính đã xác thực, kiểm tra tài khoản Active và quyền trên đối tượng. Không nhận student_id/lecturer_id của chính người thao tác từ client (ngoại trừ Manager chọn đối tượng quản lý/phân công).
- ID là integer; datetime2 biểu diễn UTC, JSON ISO 8601 có hậu tố Z; ngày `YYYY-MM-DD`, giờ `HH:mm:ss`. API không trả password_hash.
- List trả `{ "items": [...], "total": 42, "limit": 20, "offset": 0 }`; limit mặc định 20, tối đa 100; thứ tự ổn định có khóa phụ id. Các filter ID, status, q là tùy endpoint; term_id bắt buộc với lịch và báo cáo theo kỳ. Không đưa các tham số không hỗ trợ vào query SQL.
- Create 201, đọc/cập nhật 200, delete 204 không body; lock thành công 200. Validation sai kiểu/trường dùng 422. Lỗi nghiệp vụ dùng 409, lỗi quyền dùng 403, không tồn tại hoặc không thuộc sở hữu Student dùng 404, chưa xác thực 401. Không trả lỗi SQL thô ra client.
- Quy ước lỗi thống nhất (cần custom exception handler nếu dùng FastAPI mặc định):

```json
{
  "error": {
    "code": "CLASS_FULL",
    "message": "Lớp đã hết chỗ.",
    "details": { "class_id": 301 }
  }
}
```

### 6.2 Danh sách endpoint

Các path trong bảng tương đối so với `/api/v1`. Core là phạm vi demo; các báo cáo nâng cao có thể chạy SQL riêng trong SSMS.

| Method | Path | Role | Input / output chính | Query / nghiệp vụ |
| --- | --- | --- | --- | --- |
| POST | /auth/login | Public | email, password → token, user | BR-01–02 |
| GET | /auth/me | All | → user + profile | BR-01 |
| GET | /departments | All | → danh sách khoa | Danh mục |
| GET | /courses | All | q, department_id, sort? → catalog | Q02 |
| GET | /courses/{course_id}/lecturers | All | sort? → liên hệ công khai của giảng viên đủ điều kiện | Q05 |
| GET | /lecturers | All | q?, sort? (department, name, code) → giảng viên và môn phụ trách | Thịnh |
| GET | /terms | All | term?, is_current?, sort? → học kỳ và cửa sổ UTC | Danh mục |
| GET | /courses/offerings | All | course_code?, course_title?, department_name?, term?, sort? → danh sách offering | Q03 |
| GET | /offerings/{offering_id}/classes | All | → lớp, lịch, giảng viên, chỗ còn | Q04, Q10 |
| GET | /student/course-requests | Student | term_id, sort? → tiến độ đăng ký | Q07 |
| POST | /student/course-requests | Student | offering_id → course request | BR-09 |
| DELETE | /student/course-requests/{id} | Student | → 204 nếu Selected | BR-10 |
| GET | /student/class-requests | Student | term_id?, term?, sort?, q? (mã lớp, mã hoặc tên học phần) → lựa chọn lớp | Q07 |
| POST | /student/class-requests | Student | course_request_id, class_id → class request | BR-12–13 |
| PATCH | /student/class-requests/{id} | Student | class_id → class request đã đổi | BR-13 |
| DELETE | /student/class-requests/{id} | Student | → 204 nếu Selected | BR-13 |
| GET | /student/enrollments | Student | term_id? → enrollment và điểm | Q17 |
| GET | /student/schedule | Student | term_id → lịch | Q08 |
| GET | /student/history | Student | term_id?, sort? → lịch sử học tập | Q17 |
| GET | /lecturer/courses | Lecturer | → participation của bản thân | BR-05 |
| GET | /lecturer/classes | Lecturer | is_current, term_id?, q? → lớp được phân công | BR-07, Q22 |
| GET | /lecturer/classes/{id}/students | Lecturer | → roster và điểm | Q09 |
| PATCH | /lecturer/enrollments/{id}/grade | Lecturer | các trường điểm → enrollment | BR-18–19 |
| POST | /lecturer/enrollments/{id}/complete | Lecturer | → Completed | BR-19 |
| GET | /manager/users | Manager | role?, q?, status?, sort? → tài khoản | Q01 |
| POST | /manager/users | Manager | thông tin account + profile → user | BR-01–02 |
| PATCH | /manager/users/{id} | Manager | thông tin cá nhân/status/profile → user | BR-01–02 |
| GET | /manager/courses/{id}/lecturers | Manager | sort? → danh sách participation và eligibility | Q05 |
| POST | /manager/courses/{id}/lecturers | Manager | lecturer_id → participation | BR-05 |
| DELETE | /manager/courses/{id}/lecturers/{lecturer_id} | Manager | → 204 | BR-07 |
| PUT | /manager/classes/{id}/lecturer | Manager | lecturer_id (bắt buộc, không null) → class | BR-06–07 |
| GET | /manager/reports/class-capacity | Manager | term_id → sĩ số và chỗ còn | Q10–11 |
| GET | /manager/reports/course-demand | Manager | term_id → nhu cầu/chuyển đổi | Q12 |
| GET | /manager/reports/enrollments | Manager | term_id, status? → đăng ký chính thức | Q16–17 |
| GET | /manager/reports/lecturer-workload | Manager | term_id → số lớp mỗi Lecturer | Q22 |
| GET | /manager/reports/grade-statistics | Manager | term_id → thống kê final_score theo lớp | Q18 |
| GET | /manager/reports/grade-rankings | Manager | term_id → thứ hạng theo điểm thi cuối kỳ có trọng số tín chỉ | Q19 |

**CRUD dữ liệu danh mục (Manager):** với mỗi resource `departments`, `courses`, `terms`, `offerings`, `classes`, triển khai `GET /manager/{resource}`, `GET /manager/{resource}/{id}`, `POST /manager/{resource}`, `PATCH /manager/{resource}/{id}`, `DELETE /manager/{resource}/{id}`. DELETE chỉ khi không có dữ liệu phụ thuộc và không phá vỡ lịch sử; nếu không trả 409 RESOURCE_IN_USE. Manager có thể đọc cả dữ liệu đã đóng (offering/lớp khác Open) và course Inactive. Student/Lecturer mặc định chỉ thấy catalog Active và offering/lớp Open trong màn hình đăng ký; endpoint lịch sử không áp dụng filter đó.

### 6.3 Contract: authentication và tài khoản

`POST /auth/login`

Request:

```json
{"email":"student@example.edu.vn","password":"example-password"}
```

Response 200:

```json
{
  "access_token": "<access-token>", "token_type": "bearer",
  "user": {"id": 101, "email": "student@example.edu.vn", "full_name": "Nguyen Van A", "role": "Student", "status": "Active"}
}
```

401 INVALID_CREDENTIALS nếu sai thông tin; 403 ACCOUNT_SUSPENDED nếu xác thực đúng nhưng tài khoản bị khóa. Hash mật khẩu bằng thuật toán chuyên dụng như Argon2id hoặc bcrypt; không lưu plaintext.

`POST /manager/users` — tạo account và profile trong transaction:

```json
{
  "personal_email": "student@example.org",
  "full_name": "Nguyen Van A", "dob": null, "gender": null, "role": "Student",
  "profile": {"department_id": 1}
}
```

Khi tạo Student, mặc định tài khoản Active, bậc học Undergraduate và năm nhập học là năm hiện tại ở Việt Nam. Có thể bỏ qua profile. Backend cấp mã SV + năm nhập học + 5 chữ số tăng dần từ 00001 theo năm, dưới khóa trong transaction tạo tài khoản. Student gửi personal_email thay cho thông tin đăng nhập, không gửi email, password hay profile.student_code. Backend sinh email đăng nhập theo tên và hậu tố mã sinh viên ở domain example.com, băm mật khẩu ngẫu nhiên và gửi thông tin đăng nhập đến email cá nhân sau commit. Lecturer gửi personal_email và profile.department_id của khoa có email hợp lệ. Backend cấp email dạng thinhpd.lecturer.soict00123@example.com từ tên, phần trước @ của email khoa và số thứ tự trong mã GV. Mật khẩu ngẫu nhiên gửi đến email cá nhân sau commit. Manager vẫn gửi email và password. Khi bỏ qua mã, Lecturer nhận GVXXXX, Manager nhận MGRXXXX. Mỗi vai trò có dãy riêng từ 0001 đến 9999, tiếp theo hậu tố số lớn nhất đã có (kể cả MGR003). Cấp mã trong transaction có khóa, hết dãy trả 409 DUPLICATE_CODE. Bấm ảnh hoặc tên ở góc phải để xem hồ sơ từ GET /auth/me.

Response 201: user như login (không có token) và profile gồm `user_id`, `student_code`, `department_id`, `admission_year`. Với Lecturer, profile gồm `lecturer_code`, `department_id`; Manager gồm `manager_code`. Server sinh Users.id, trạng thái Active và password_hash. PATCH chỉ sửa các trường được phép, giữ nguyên role và id. Profile phải khớp role. Cả `PATCH /manager/users/{id}` và `PATCH /users/{id}` từ chối toàn bộ yêu cầu với `422 INVALID_INPUT` nếu có `profile.student_code` hoặc `profile.lecturer_code`, kể cả giá trị cũ hoặc null. Manager vẫn được sửa `profile.manager_code` của tài khoản Manager. 409 DUPLICATE_EMAIL hoặc DUPLICATE_CODE nếu trùng.

### 6.4 Contract: danh mục và lớp

Các trường request create (PATCH nhận tập con các trường được phép sửa; id luôn do server sinh):

| Resource | Request body | Validation |
| --- | --- | --- |
| departments | name, email? | name bắt buộc và unique |
| courses | course_code, title, description?, credit, department_id, progress_weight?, final_weight?, status? | tạo Active, hai trọng số theo BR-19, code unique, credit 1–5, department tồn tại |
| terms | academic_year, semester, is_current?, course_reg_start?, course_reg_end?, class_reg_start?, class_reg_end? | cặp kỳ duy nhất, kiểm tra cửa sổ sau khi ghép PATCH với dòng đã khóa |
| offerings | course_id, term_id, status? | course Active khi tạo; cặp duy nhất |
| classes | offering_id, class_code, lecturer_id, room, day_of_week, start_time, end_time, capacity, status? | offering hợp lệ, mã lớp unique toàn bảng, Lecturer Active có participation, lịch hợp lệ, capacity 1–800 |

Manager PATCH /manager/terms/{id} với {"is_current":true} để đổi kỳ nguyên tử. false chỉ bỏ cờ của kỳ được chọn. Datetime đầu vào cần múi giờ, UI nhập Asia/Ho_Chi_Minh, DB lưu UTC. Gửi cả hai giá trị null để đóng một cửa sổ. PATCH ở cả hai API chỉ chấp nhận trọng số trùng giá trị gốc. Nếu thay đổi, từ chối toàn bộ yêu cầu với 409 RESOURCE_IN_USE. POST /courses và POST /manager/courses tạo học phần Active, mặc định 50/50 nếu bỏ qua cả hai trọng số.

POST /manager/terms chỉ nhận cặp (academic_year, semester) lớn hơn kỳ hiện tại khi có kỳ hiện tại. Khi tạo hoặc sửa kỳ, nhập ngày, giờ và phút (UTC+7) cho cả hai cửa sổ đăng ký học phần và đăng ký lớp. Cho phép mọi phút từ 00 đến 59. UI gửi mốc UTC, đóng đúng thời điểm kết thúc, không cộng thêm ngày. Để trống cả hai mốc để đóng một giai đoạn. PATCH không tự làm tròn các mốc cũ.

Khi tạo hoặc đổi lịch lớp trên giao diện, chọn tiết đầu và tiết cuối theo [khung giờ HUST](https://ctt.hust.edu.vn/DisplayWeb/DisplayBaiViet?baiviet=33321), trong cùng kíp (1–6, 7–12, 13–14). Import lớp dùng `first_period` và `last_period` theo cùng quy tắc. FE chuyển tiết sang `start_time` và `end_time`. API vẫn nhận giờ HH:mm (UTC+7), chính xác đến phút. Giờ kết thúc phải sau giờ bắt đầu trong cùng ngày. Giữ nguyên giờ lớp cũ khi sửa trường khác. Kiểm tra BR-06/07 và khóa giảng viên khi tạo, đổi phân công, chuyển offering hay đổi lịch. Trùng giờ với lớp khác cùng giảng viên, kỳ và ngày trả 409 SCHEDULE_CONFLICT, hai khoảng nối tiếp hợp lệ.

Theo quyết định ngày 21/12/2026, `POST /manager/classes` bắt buộc có `lecturer_id` ngay khi tạo theo BR-06. Đổi giảng viên qua PUT assignment riêng, không gửi `lecturer_id` trong PATCH. Dấu `?` nghĩa là optional; các cột nullable có thể nhận null. Create trả 201 với bản ghi đã tạo và id; PATCH trả 200 với bản ghi mới. Không cho phép đổi FK đã có dữ liệu phụ thuộc theo BR-16. Các trường không nullable hoặc immutable không nhận null.

Ví dụ `GET /offerings/21/classes` trả 200:

```json
{
  "items": [{
    "id": 301, "offering_id": 21, "class_code": "CLS001",
    "lecturer_id": 201, "lecturer_name": "Tran Van B",
    "room": "D3-201", "day_of_week": 2, "start_time": "07:00:00", "end_time": "09:00:00",
    "capacity": 40, "enrolled_count": 39, "remaining_seats": 1, "status": "Open"
  }], "total": 1, "limit": 20, "offset": 0
}
```

Sĩ số là dữ liệu tính tại thời điểm đọc, không phải cam kết giữ chỗ. Theo DDL hiện hành, `lecturer_id`, `lecturer_name`, phòng và lịch luôn có giá trị; client vẫn nên chịu được null nếu sau này schema cho phép lớp chưa phân công.

### 6.5 Contract: giai đoạn chọn học phần

`POST /student/course-requests`

Request:

```json
{"offering_id":21}
```

Response 201:

```json
{"id":501,"student_id":101,"offering_id":21,"status":"Selected","selected_at":"2026-09-01T02:00:00Z","locked_at":null}
```

409 COURSE_ALREADY_SELECTED, OFFERING_CLOSED, COURSE_INACTIVE, CREDIT_LIMIT_EXCEEDED hoặc REGISTRATION_CLOSED. 404 OFFERING_NOT_FOUND.

Hệ thống tự chốt theo Student và kỳ trong một transaction. DELETE chỉ khi còn hạn và Selected. Không có API khóa thủ công.

### 6.6 Contract: giai đoạn chọn lớp và đăng ký chính thức

`POST /student/class-requests`

Request:

```json
{"course_request_id":501,"class_id":301}
```

Response 201:

```json
{"id":601,"course_request_id":501,"class_id":301,"status":"Selected","selected_at":"2026-09-01T03:00:00Z","locked_at":null}
```

- 404 nếu course request không tồn tại/không thuộc Student hoặc lớp không tồn tại.
- 409 COURSE_REQUEST_NOT_LOCKED, CLASS_OFFERING_MISMATCH, CLASS_ALREADY_SELECTED, CLASS_CLOSED, CLASS_FULL hoặc OFFERING_CLOSED/COURSE_INACTIVE.
- PATCH `/student/class-requests/601` nhận `{"class_id":302}`; trả class request với class_id mới và selected_at mới. Các kiểm tra như lúc tạo; class request Locked trả REQUEST_LOCKED. DELETE chỉ cho Selected.

POST và PATCH trả 409 SCHEDULE_CONFLICT khi trùng lịch, 409 REGISTRATION_CLOSED khi hết hạn. Hệ thống tự chốt lớp theo BR-14–17. Mỗi lần chốt thành công tạo đúng một enrollment Verified. Không có API khóa thủ công.

### 6.7 Contract: participation và phân công

`POST /manager/courses/11/lecturers`

```json
{"lecturer_id":201}
```

Response 201:

```json
{"id":801,"lecturer_id":201,"course_id":11}
```

409 PARTICIPATION_EXISTS hoặc LECTURER_INACTIVE; 404 nếu course/Lecturer không tồn tại. DELETE trả 409 PARTICIPATION_IN_USE nếu còn assignment theo BR-07.

`PUT /manager/classes/301/lecturer`

```json
{"lecturer_id":201}
```

Response 200 (trả đầy đủ class như 6.4; các trường tính toán có thể được bổ sung). 409 LECTURER_NOT_PARTICIPATING, LECTURER_INACTIVE hoặc CLASS_ASSIGNMENT_LOCKED nếu thay đổi assignment khi đã có enrollment. `lecturer_id: null` trả 422 VALIDATION_ERROR theo BR-06 và DDL. PUT cùng giá trị hiện tại là idempotent.

### 6.8 Contract: điểm và hoàn tất enrollment

`PATCH /lecturer/enrollments/701/grade`

```json
{"progress_score":8.5,"final_score":9.0}
```

Response 200:

```json
{"id":701,"class_request_id":601,"status":"Verified","progress_score":8.5,"final_score":9.0,"letter_grade":"A"}
```

PATCH chỉ cập nhật trường gửi lên; null xóa điểm nháp, bỏ trường thì giữ nguyên. Validate decimal tối đa hai chữ số phần thập phân, trong [0,10]. Từ chối trường letter_grade với 422 VALIDATION_ERROR. Đọc lại kết quả sau trigger. 403 FORBIDDEN nếu không được phân công lớp; 422 INVALID_SCORE hoặc VALIDATION_ERROR; 409 ENROLLMENT_COMPLETED nếu đã chốt.

`POST /lecturer/enrollments/701/complete` — không body; kiểm tra đủ điểm, cập nhật status Completed, trả 200 với enrollment. 409 GRADE_INCOMPLETE nếu thiếu điểm. Gọi lại khi Completed trả bản ghi hiện có nếu vẫn có quyền.

### 6.9 Contract: màn hình đọc dữ liệu và báo cáo

Các endpoint list dùng envelope ở 6.1. Các field dưới đây là output tối thiểu cho mỗi item; ID và tên được lấy từ JOIN, không phải cột mới trong database.

Các route tương thích `GET /courses` và `GET /courses/offerings` giữ dạng mảng JSON. Không còn bộ lọc exact lecturer_name. Giữ tên giảng viên trong response lịch học và trường lecturer trong payload ghi legacy. Offering của Student lấy từ vw_CurrentCourseOfferings (kỳ hiện tại, Active/Open), ưu tiên khoa của Student đăng nhập khi sort=department. Lecturer thấy cùng phạm vi. Manager tra được tất cả kỳ. Các filter LIKE nhận văn bản literal, escape %, _ và [.

GET /terms và /manager/terms hỗ trợ term, is_current, sort=academic_year (mặc định) hoặc semester, sắp giảm dần theo khóa chính rồi khóa còn lại và id ổn định. GET /manager/courses nhận q, inactive_only. GET /manager/offerings và /manager/classes nhận q, archive, is_current. Các danh sách học phần, offering, lớp Manager, tài khoản, giảng viên theo học phần, request và lịch sử nhận `sort=department` (mặc định), `name` hoặc `code`. Sắp tăng dần trước khi phân trang, dùng ID làm khóa cuối. Khoa NULL xếp cuối. Với lớp Manager, name là tên học phần và code là mã lớp. Với request và lịch sử, dùng tên hoặc mã học phần. Trong từng nhóm lớp của một học phần, UI giữ thứ tự lịch học mặc định, hoặc xếp theo tên giảng viên hay mã lớp. Lịch sử vẫn nhóm kỳ mới nhất trước. Sắp xếp hiển thị không đổi thứ tự chốt lớp.

Các danh sách Manager dùng archive=true cho Old records, false cho phần còn lại và bỏ qua để xem tất cả. GET /terms và /manager/terms so sánh (academic_year, semester) với kỳ hiện tại, chỉ kỳ nhỏ hơn là cũ. Khi không có kỳ hiện tại, không tự suy diễn kỳ đã qua. Offering và lớp thuộc kỳ cũ hoặc có trạng thái khác Open ở lớp tương ứng hay offering, hoặc có học phần Inactive, thuộc Old records. Kỳ tương lai vẫn hiển thị ở màn hình quản lý. GET /manager/users đưa tài khoản khác Active vào Old records. Với catalog, inactive_only=true lấy Inactive và false lấy Active. Báo cáo theo kỳ và lịch sử Student vẫn truy vấn được dữ liệu cũ theo contract riêng.

GET chi tiết, POST và PATCH trả về một object có cùng các trường như mỗi phần tử trong mảng. `class_count` tính tất cả lớp của offering, kể cả lớp đã đóng, và bằng 0 với offering chưa có lớp.

| Endpoint / nhóm | Output mỗi item | Điều kiện |
| --- | --- | --- |
| /departments | id, name, email | Danh mục |
| /courses | id, course_code, title, description, credits, department_id, department_name, status, progress_weight, final_weight | Catalog tương thích. Manager có thêm weights_locked luôn bằng true. API /manager/courses dùng credit và phân trang theo §6.1. |
| /terms | id, academic_year, semester, is_current, course_reg_start, course_reg_end, class_reg_start, class_reg_end, course_reg_open, class_reg_open | Cờ mở tính theo SYSUTCDATETIME() |
| /courses/{course_id}/lecturers | lecturer_code, full_name, email, department_name | Page, department_name nullable, Active có participation |
| /lecturers | lecturer_code, full_name, email, department_name, courses[{course_code,title}] | Page, LIKE bỏ dấu kể cả đ/Đ, không trả trạng thái tài khoản |
| /manager/classes | Các field lớp §6.4 và course_code, title, department_name, academic_year, semester, term, is_current | Page |
| /courses/offerings | id, course_id, course_code, course_name, description, credits, department_id, department_name, course_status, term_id, academic_year, semester, term, is_current, status, class_count | Các bộ lọc kết hợp bằng AND. Mã, tên học phần và đơn vị tìm theo LIKE không phân biệt hoa thường. Kỳ tìm theo một phần mã năm học và học kỳ (ví dụ 20261). |
| /student/course-requests | course_request_id, offering_id, term_id, course_code, title, credits, course_request_status, course_locked_at, class_code, status, selected_at, locked_at, class_request_id, class_request_status, class_id, enrollment_id, enrollment_status | Chỉ bản thân, field từ bảng con nullable. Thêm term_credits ở cấp trang theo bàn giao Trí |
| /student/class-requests | id, course_request_id, class_id, class_code, term_id, status, selected_at, locked_at | Chỉ bản thân |
| /student/enrollments, /student/history | enrollment_id, class_request_id, term_id, academic_year, semester, course_code, title, credit, class_code, status, progress_score, final_score, letter_grade, registered_at | registered_at lấy từ class request.locked_at. History chỉ is_current=0, năm học và học kỳ giảm dần, lọc course_code, course_title, term, progress_score, final_score, letter_grade |
| /student/schedule | enrollment_id, class_id, class_code, course_code, title, room, day_of_week, start_time, end_time, lecturer_name | Chính thức, theo term |
| /lecturer/courses | participation_id, course_id, course_code, title | Chỉ participation của Lecturer |
| /lecturer/classes | id, class_code, offering_id, course_code, title, term_id, academic_year, semester, is_current, room, day_of_week, start_time, end_time, capacity, enrolled_count, status | Chỉ lớp được phân công |
| /lecturer/classes/{id}/students | enrollment_id, student_id, student_code, full_name, email, status, progress_score, final_score, letter_grade | Chỉ lớp được phân công; không lấy class request nháp |
| /manager/courses/{id}/lecturers | participation_id, lecturer_id, lecturer_code, full_name, account_status, eligible | eligible = Active |
| /manager/reports/class-capacity | class_id, class_code, course_code, capacity, enrolled_count, remaining_seats | Bao gồm lớp trống |
| /manager/reports/course-demand | offering_id, course_code, title, total_course_requests, locked_requests, enrolled_count, conversion_percent, demand_rank, previous_enrolled | Tỷ lệ NULL nếu chưa khóa, LAG lấy lần mở trước của môn |
| /manager/reports/enrollments | enrollment_id, student_code, full_name, course_code, class_code, term_id, status, progress_score, final_score, letter_grade | Chỉ enrollment chính thức |
| /manager/reports/lecturer-workload | lecturer_id, lecturer_code, full_name, class_count | Bao gồm giảng viên chưa có lớp |
| /manager/reports/grade-statistics | class_id, class_code, course_code, graded, ungraded, average, median, modes, variance, stddev | final_score khác NULL, kể cả 0. Giữ mọi mode đồng hạng. VAR và STDEV mẫu NULL khi n < 2. Lớp trống có modes=[] |
| /manager/reports/grade-rankings | student_code, full_name, weighted_score, row_number, score_rank, dense_rank | Q19 Completed, bỏ tổng tín chỉ 0, ROW_NUMBER có khóa phụ student_id, RANK và DENSE_RANK giữ đồng hạng |

### 6.10 Ma trận lỗi nghiệp vụ chính

| HTTP | Error code | Ý nghĩa |
| --- | --- | --- |
| 401 | INVALID_CREDENTIALS / UNAUTHENTICATED | Đăng nhập sai hoặc thiếu token hợp lệ |
| 403 | FORBIDDEN / ACCOUNT_SUSPENDED | Sai role, quyền lớp hoặc tài khoản bị khóa |
| 404 | RESOURCE_NOT_FOUND | ID không tồn tại hoặc request không thuộc Student |
| 409 | DUPLICATE_EMAIL / DUPLICATE_CODE / DUPLICATE_RESOURCE | Vi phạm UNIQUE |
| 409 | REGISTRATION_CLOSED / CREDIT_LIMIT_EXCEEDED | Ngoài cửa sổ hoặc vượt 25 tín chỉ |
| 409 | COURSE_ALREADY_SELECTED / CLASS_ALREADY_SELECTED | Lựa chọn trùng |
| 409 | COURSE_REQUEST_NOT_LOCKED / REQUEST_LOCKED | Sai thứ tự hoặc đã khóa |
| 409 | CLASS_OFFERING_MISMATCH | Lớp không thuộc offering của course request |
| 409 | COURSE_INACTIVE / OFFERING_CLOSED / CLASS_CLOSED | Không cho đăng ký mới |
| 409 | CLASS_FULL / SCHEDULE_CONFLICT / CAPACITY_TOO_SMALL | Vi phạm điều kiện đăng ký hoặc sức chứa |
| 409 | PARTICIPATION_EXISTS / PARTICIPATION_IN_USE / LECTURER_NOT_PARTICIPATING / LECTURER_INACTIVE / CLASS_ASSIGNMENT_LOCKED | Vi phạm quy tắc phân công |
| 409 | GRADE_INCOMPLETE / ENROLLMENT_COMPLETED | Vi phạm quy trình chốt điểm |
| 409 | RESOURCE_IN_USE | Không thể xóa/sửa quan hệ đang được sử dụng |
| 422 | VALIDATION_ERROR / INVALID_SCORE | Input không hợp lệ |
| 500 | DATA_INTEGRITY_ERROR / INTERNAL_ERROR | Bất thường nội bộ; ghi log, không lộ SQL |

Có thể dùng code NOT_FOUND riêng theo resource như OFFERING_NOT_FOUND; thống nhất OpenAPI và frontend trước khi triển khai.

## 7. Dữ liệu mẫu và kiểm thử

### 7.1 Quy mô seed data

| Bảng | Số lượng gợi ý |
| --- | --- |
| Departments | 3–5 |
| Users | Tổng đúng số hồ sơ Student + Lecturer + Manager |
| Students | 30–70 |
| Lecturers | 5–15 |
| Managers | 1–3 |
| Courses | 20–40 |
| Terms | 3–6 |
| CourseOfferings | 30–80 |
| CourseClasses | 40–100 |
| LecturersCourseParticipations | 30–80 |
| StudentCourseRequests | 100–300 |
| StudentClassRequests | 70–220, không vượt số course request Locked |
| StudentEnrollments | 50–180, không vượt số class request và sức chứa |

Các khoảng là mục tiêu, không phải số độc lập; đảm bảo số class request Locked bằng số enrollment. Thứ tự seed: Users, Departments → Students/Lecturers/Managers, Courses, Terms → CourseOfferings, LecturersCourseParticipations → CourseClasses, StudentCourseRequests → StudentClassRequests → StudentEnrollments. Mỗi dòng request phải thỏa CHECK ở mục 4.3; class request chỉ thuộc course request Locked; mỗi class request Locked có đúng một enrollment và ngược lại.

Dữ liệu cần có course Active/Inactive, offering và lớp Open/Closed; lớp trống, còn một chỗ, đầy; lecturer có participation nhưng chưa được phân công, lecturer phụ trách nhiều lớp; Student chưa chọn, đã chọn, khóa course chưa chọn lớp, chọn lớp chưa khóa, đã có enrollment, đã hoàn tất điểm; một course mở qua nhiều kỳ. Dữ liệu sai chỉ tạo trong test riêng có rollback, không đưa vào seed chuẩn.

Seed mới có 37 Student, 6 Lecturer, 3 Manager, 20 Course, 3 Term, 40 offering, 46 lớp và 127 enrollment. Xem [hướng dẫn demo](CLASS_REGISTRATION.md). Kiểm tra Q25 bằng SELECT * FROM dbo.vw_IntegrityIssues, kết quả mong đợi 0 dòng.

### 7.2 Checklist kiểm thử

| ID | Tình huống | Kết quả kỳ vọng |
| --- | --- | --- |
| T01 | Trùng email, mã hồ sơ, course_code, tên khoa | UNIQUE từ chối |
| T02 | Tạo trùng cặp term, offering, class_code, participation hoặc course request | UNIQUE ghép từ chối |
| T03 | FK không tồn tại, status sai, capacity <= 0 hoặc > 800, credits < 0 hoặc > 5 | DDL từ chối |
| T04 | Tạo user và profile thất bại ở bước sau | Rollback; không có user mồ côi |
| T05 | Role không khớp hồ sơ, tài khoản Suspended | Từ chối nghiệp vụ / API |
| T06 | Lecturer không có participation hoặc không Active được phân công | 409; class không đổi |
| T07 | Xóa participation đang dùng | 409; dữ liệu không đổi |
| T08 | Student chọn course trùng hoặc offering Closed | 409 |
| T09 | Khóa course theo term | Không ảnh hưởng kỳ khác; gọi lại an toàn |
| T10 | Chọn lớp khi course request chưa Locked hoặc lớp sai offering | 409; không tạo class request |
| T11 | Tạo class request thứ hai cho cùng course request | 409 CLASS_ALREADY_SELECTED; service bảo vệ (DDL không có UNIQUE `course_request_id`) |
| T12 | Đổi lớp khi Selected | Thành công; không tăng sĩ số |
| T13 | Khóa class request hợp lệ | Locked + đúng một enrollment Verified, `course_request_id` khớp cha |
| T14 | Hai transaction cạnh tranh một chỗ cuối | Một thành công, một CLASS_FULL |
| T15 | Insert enrollment lỗi sau khi update class request | Rollback cả hai thao tác |
| T16 | Gọi lock hai lần cùng request | Cùng enrollment; không trùng |
| T17 | Đổi/xóa request đã Locked | 409 |
| T18 | Giảm capacity dưới sĩ số | 409 |
| T19 | Hai lớp trùng lịch khi chọn, đổi hoặc tự chốt | 409 khi chọn hoặc đổi, giữ Selected khi tự chốt thất bại. Lớp nối tiếp được phép |
| T20 | Student truy cập request người khác; Manager đăng ký hộ | 404 hoặc 403 tùy endpoint |
| T21 | Lecturer không được phân công xem roster/sửa điểm | 403 |
| T22 | Điểm ngoài miền, điểm có quá hai chữ số thập phân | 422 hoặc CHECK từ chối giá trị ngoài miền |
| T23 | Complete khi thiếu điểm; sửa điểm đã Completed | 409 |
| T24 | Lớp không có enrollment nhưng có nhiều request nháp | Sĩ số 0 |
| T25 | Đóng lớp/offering hoặc retire course đã có enrollment | Lịch sử vẫn truy vấn được |
| T26 | Q25 kiểm tra bất thường trên seed chuẩn | 0 dòng |
| T27 | Request `selected_at` NULL; status Cancelled; Selected có `locked_at`; Locked thiếu `locked_at` hoặc `locked_at < selected_at` (cả hai bảng request) | DDL từ chối |
| T28 | Chuyển kỳ, bỏ cờ, cặp cửa sổ thiếu hoặc đảo, đổi UTC+7 | Đúng tối đa một kỳ, ngày sai bị từ chối, không ghi đè trạng thái khác |
| T29 | Thiếu một trọng số, sai tổng, sửa ngay sau khi tạo hoặc sau khi có điểm, UPDATE nhiều dòng | 422/409 hoặc DDL từ chối, không sửa một phần |
| T30 | Hết hạn, tranh mốc 25 tín chỉ | 409 khi Student ghi quá hạn. Tự chốt theo hai đợt, giữ nháp khi hết chỗ |
| T31 | Báo cáo có lớp trống, NULL, điểm 0, đồng hạng | Giữ lớp trống, không đếm trùng, tính trên toàn kỳ trước phân trang |

Test đồng thời T14 phải dùng hai connection/session thực tế, không chỉ gọi tuần tự. Kiểm tra cả response API lẫn dữ liệu sau commit/rollback.

## 8. Definition of Done

### Database

- [ ] ERD/DBML đúng 13 bảng; DDL thống nhất PK, FK, UNIQUE, CHECK, DEFAULT và index cần thiết.
- [ ] Seed script chạy được trên database mới, đúng FK và nghiệp vụ.
- [ ] Tối thiểu 15 query đã kiểm thử, ưu tiên Q05, Q07–Q14, Q17–Q19, Q25–Q26 và các query danh mục.
- [ ] Có test cho hai giai đoạn, participation, điểm, truy vấn lớp trống/đầy, rollback và concurrency.
- [ ] Có hướng dẫn backup/restore SQL Server.

### Backend và frontend

- [ ] FastAPI kết nối SQL Server bằng query có tham số; xác thực, phân quyền và validation.
- [ ] API core theo contract, Swagger/OpenAPI cập nhật và test lỗi nghiệp vụ.
- [ ] Khóa lớp tạo enrollment trong một transaction, không vượt capacity, không trùng.
- [ ] UI Student: catalog, chọn học phần, chọn lớp, xem kết quả tự chốt, lịch và điểm.
- [ ] UI Lecturer: participation, lớp phụ trách, roster, nhập/chốt điểm.
- [ ] UI Manager: danh mục, participation, assignment, tài khoản, báo cáo nhu cầu và sức chứa.

### Báo cáo và demo

- [ ] README hướng dẫn cài đặt, tạo database, seed, chạy API và frontend.
- [ ] Repository lưu DDL, seed, query, tests và tài liệu; không commit secret.
- [ ] Mỗi query demo có mục tiêu, kết quả kỳ vọng và giải thích JOIN/aggregate.
- [ ] Có thể tái tạo demo từ database trống.

## 9. Rủi ro, giới hạn và quyết định cần thống nhất

| Vấn đề | Giải pháp / giới hạn |
| --- | --- |
| Ảnh ERD không thể hiện đầy đủ UNIQUE ghép, DEFAULT, IDENTITY, CHECK | Đã chốt giữ DDL hiện hành (mục 1.5); ảnh ERD chỉ còn là thiết kế logic. |
| DDL không có UNIQUE `StudentClassRequests.course_request_id` và `StudentEnrollments.class_request_id`; có cột dư `student_id`, `course_request_id` | Service khóa course request cha và kiểm tra trước khi ghi (BR-12, BR-14); Q25 phát hiện dữ liệu lệch. Nếu muốn DB tự bảo vệ, cần đề xuất thêm UNIQUE riêng và được duyệt. |
| Quy trình chuyển sang Studying, Dropped và ngữ nghĩa Ongoing, Close chưa có | Giữ Proposed; API không tạo các giá trị này. Đã chốt Dropped vẫn chiếm chỗ (BR-15). |
| Quản lý participation trong demo | Manager quản lý; bảng chỉ lưu quan hệ, không lưu trạng thái hoặc lịch sử phê duyệt. |
| Cửa sổ và khóa cấp kỳ | Hai cặp UTC theo Terms. Không suy ra cờ khóa cấp Student/term. Kiểm tra hạn khi ghi và tự chốt sau hạn. |
| Chọn lớp có giữ chỗ hay không | Demo chọn không giữ chỗ, chỉ khóa lớp mới tạo enrollment; cần thống nhất với yêu cầu thực tế. |
| UNIQUE giới hạn một class request/course request và một enrollment/class request | Đổi lớp bằng update trước khóa; chưa hỗ trợ lưu lịch sử đổi/hủy/đăng ký lại. |
| Đăng ký đồng thời, sửa capacity và trùng lịch | Transaction và khóa dữ liệu nhất quán, test concurrency. |
| Một lớp chỉ có một lịch tuần và một lecturer | Không hỗ trợ nhiều ca học, đồng giảng dạy hay lịch theo ngày cụ thể. |
| Điểm tổng kết và điểm chữ | Đã chốt BR-19. Khánh phụ trách trigger và API điểm. GPA chính thức nằm ngoài phạm vi. |
| JOIN sai cardinality | Dùng đúng chuỗi FK, pre-aggregate khi JOIN nhiều nhánh 1-N; kiểm thử kết quả. |
| Frontend chiếm quá nhiều thời gian | Bootstrap đơn giản, ưu tiên SQL và nghiệp vụ. |

Ngoài phạm vi: thanh toán học phí, tích hợp trường, thông báo realtime, tự động xếp lịch toàn trường, lịch sử phê duyệt nguyện vọng, hủy enrollment sau khóa, microservices và hệ thống analytics độc lập.

**Thứ tự ưu tiên:** schema và integrity → seed data → SQL queries → transaction đăng ký và phân công → API contract → giao diện tối thiểu → kiểm thử và demo.
