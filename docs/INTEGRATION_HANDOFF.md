# Bàn giao tích hợp đăng ký và điểm

Cập nhật ngày 27/12/2026. Contract đã được Tân xác nhận. Phạm vi chạy được phải kiểm tra trong OpenAPI và test của từng nhánh. Việc có màn hình hoặc DTO trong tài liệu không chứng minh backend đã có endpoint.

## 1. Quyền sửa file và thứ tự tích hợp

- Tân quản lý DDL và seed 02–05, các file nền 06–09, migration, registry `backend/app/api.py`, fixture courses, frontend và tài liệu chung. Giữ router tĩnh `/courses/offerings` trước `/courses/{course_id}`. Module reports đã đăng ký. Tân chỉ import router của thành viên khi module có mặt.
- Thịnh sở hữu identity và `10_security_roles.sql`. Trí sở hữu registration/course, schedule, history. Khánh sở hữu registration/class và enrollment. Trong registration/confirmation, Trí phụ trách hàm khóa course theo term, Khánh phụ trách hàm khóa class và ghi enrollment. Để tránh sửa chồng, Trí tích hợp thay đổi chung của RegistrationFilterQuery và list_requests, Khánh cung cấp điều kiện theo lớp và test.
- Mỗi bạn nộp SQL riêng theo loại, ví dụ `07_views_khanh.sql`, `08_procedures_triggers_thinh.sql` nếu có object tương ứng. Không định nghĩa lại object của bạn khác. Tích hợp theo thứ tự bảng → constraint → index → seed → function → view → procedure/trigger → report → RBAC. Xem danh sách script cần chạy trong [README](../README.md).
- Chạy script 05 trước trigger tính điểm. Seed có sẵn điểm chữ hợp lệ. Trên DB cũ dùng migration riêng, không nạp lại seed. Dùng `OUTPUT INSERTED.id INTO @changed` và đọc lại hàng sau trigger cho thao tác có trigger cùng loại. Tân đã áp dụng cho UPDATE dùng chung. insert_enrollment trong registration/confirmation/repository.py cũng dùng OUTPUT INTO để tương thích trigger tính điểm.

## 2. Quy ước HTTP

Base `/api/v1`, tài khoản Active qua Bearer. ID là số nguyên dương, không nhận danh tính người thao tác từ query hoặc body. ``Page<T>`` gồm `items: T[]`, `total: int`, `limit: int` mặc định 20 và tối đa 100, `offset: int` mặc định 0. Thứ tự ổn định, lọc trước phân trang. GET `/courses` và `/courses/offerings` giữ dạng mảng. `?` sau tên là tùy chọn. Điểm là JSON number hoặc null, không thay null bằng 0. Thời điểm là chuỗi ISO 8601 UTC kết thúc bằng Z. Giờ học là HH:mm:ss, thứ Hai là 1. Tìm literal qua tham số, escape cả %, _ và [ khi dùng LIKE. Kỳ hiển thị theo mã năm ghép học kỳ, ví dụ 20261.

POST tạo trả 201, DELETE trả 204 trống, GET/PATCH/complete trả 200. Lỗi dùng `{"error":{"code":"...","message":"...","details":{}}}`. Áp dụng §6.10, 401 thiếu xác thực, 403 sai quyền, 404 khi tài nguyên Student không thuộc người gọi, 422 sai payload. Không trả chẩn đoán SQL.

## 3. Thịnh · Danh bạ, RBAC và SMTP trên nhánh tích hợp identity

`GET /lecturers` cho tài khoản đăng nhập, nhận `q?`, `sort?` (department mặc định, name hoặc code), limit, offset. Tìm theo tên, mã giảng viên, email, môn phụ trách. Trả một phần tử mỗi giảng viên Active, kể cả khi phụ trách nhiều môn. Nếu chưa phụ trách môn nào thì trả `courses: []`. Mỗi item chỉ có các trường sau.

~~~text
PublicLecturer = {full_name: string, lecturer_code: string, email: string, department_name: string|null}
LecturerCatalogItem = PublicLecturer + {courses: {course_code: string, title: string}[]}
~~~

Dùng `dbo.vw_PublicLecturers`, `dbo.fn_RemoveVietnameseDiacritics`, COLLATE Vietnamese_CI_AI và xử lý đ/Đ trên cả hai vế. Test tên có dấu, bỏ dấu, ký tự LIKE, trùng tên, không lộ dob, gender, password_hash và account status. Không tái dùng Manager user DTO. Tân đã cung cấp `GET /courses/{course_id}/lecturers` trả `Page<PublicLecturer>` theo participation đủ điều kiện. API quản lý participation giữ riêng.

Sau schema nền, chạy lần lượt `06_functions_thinh.sql`, `07_views_thinh.sql` và `10_security_roles.sql`. Role `cem_directory_reader` được đọc view danh bạ và gọi hàm chuẩn hóa. Người triển khai quản lý membership riêng.

Với Student, POST /manager/users nhận personal_email và full_name, có thể gửi profile.admission_year. Bỏ email, password và profile.student_code khỏi payload. Response 201 chứa email đăng nhập được sinh ra. Sau commit backend gửi email đăng nhập và mật khẩu ngẫu nhiên đến personal_email. Lecturer cũng gửi personal_email, bắt buộc profile.department_id của khoa có email hợp lệ, bỏ email, password và lecturer_code. Ví dụ khoa soict@example.org và mã GV0123 cho hậu tố .lecturer.soict00123@example.com. Manager giữ contract cũ. Các tài khoản cũ giữ nguyên email đăng nhập. Cấu hình SMTP_HOST, SMTP_PORT (mặc định 587), SMTP_FROM và cặp SMTP_USERNAME/SMTP_PASSWORD nếu relay yêu cầu đăng nhập. Backend dùng STARTTLS và xác minh chứng chỉ. Khi cấu hình thiếu hoặc relay lỗi, tài khoản đã tạo vẫn trả 201, backend ghi lỗi theo user_id. Mỗi lần tạo chỉ thử gửi một lần.

## 4. Trí · Đã có backend

SQL của Trí đã gộp vào `06_functions.sql`, `07_views.sql` và `08_procedures_triggers.sql`. Mỗi số chỉ chạy một lần. Test: `tests/unit/test_registration.py`, `tests/unit/test_student_records.py`, `tests/integration/test_course_requests_sqlserver.py` và `tests/integration/test_student_records_sqlserver.py`.

- `GET /student/course-requests` nhận term_id?, q? (mã hoặc tên học phần), term?, limit, offset. Giữ tất cả field Q07 cũ, có term_id và credits trong từng dòng, term_credits ở cấp trang. Khi truyền term_id, tổng Selected + Locked của toàn kỳ trước q và phân trang, kể cả khi trang rỗng. Nếu không có term_id, trả null. FE tạm tra credits theo course_code trong catalog đăng nhập khi backend chưa trả tổng. Nếu không thể xác minh đầy đủ thì hiện dấu gạch.
- `POST /student/course-requests` nhận {offering_id}, trả CourseRequest. `DELETE /student/course-requests/{id}` chỉ cho Selected. FastAPI tự chốt toàn bộ lựa chọn hợp lệ theo Student và kỳ khi đến course_reg_end.
- `GET /student/schedule` bắt buộc term_id, trả `Page<Meeting>` theo day_of_week, start_time, class_id. Chỉ Verified/Studying/Completed của bản thân.
- `GET /student/history` trả `Page<History>` theo academic_year DESC, semester DESC, enrollment_id. Chỉ kỳ is_current=0. Nhận term_id?, term?, course_code?, course_title?, progress_score?, final_score?, letter_grade?. Lọc điểm theo giá trị chính xác, giữ điểm 0. Không lọc trạng thái hiện tại của catalog/offering/lớp. registered_at lấy từ class request locked_at.

~~~text
Request = {id, status: Selected|Locked, selected_at: UTC, locked_at: UTC|null}
CourseRequest = Request + {student_id, offering_id}
Q07 = {course_request_id, offering_id, term_id, course_code, title, credits, status,
       selected_at, locked_at, course_request_status, course_locked_at, class_request_id,
       class_request_status, class_id, class_code, enrollment_id, enrollment_status}
Meeting = {enrollment_id, class_id, class_code, course_code, title, room, day_of_week,
           start_time, end_time, lecturer_name}
Grades = {progress_score: number|null, final_score: number|null, letter_grade: string|null}
History = Grades + {enrollment_id, class_request_id, term_id, academic_year, semester,
                    course_code, title, credit, class_code, status, registered_at}
~~~

Các field con chưa tồn tại trong Q07 là null. DTO đọc request hiện còn cho phép selected_at null để tương thích, DDL yêu cầu NOT NULL. Trí bàn giao `fn_StudentTermCredits(@student_id,@term_id)`, `sp_LockCourseRequestsByTerm`, `vw_StudentTranscript` và test hai connection tranh giới hạn 25. Khóa dòng Students trước khi kiểm tra, phối hợp với Khánh vì helper ghi hiện dùng XLOCK, HOLDLOCK. Vượt 25 trả 409 CREDIT_LIMIT_EXCEEDED. Kiểm tra cả khi chọn và khóa.

## 5. Khánh · Đăng ký lớp và điểm

- `GET /offerings/{offering_id}/classes` giữ `Page<OfferingClass>` §6.4 theo day_of_week, start_time, id. `GET /student/class-requests` nhận term_id?, q?, term?, sort?, limit, offset. q tìm theo mã lớp, mã hoặc tên học phần. Trả `Page<ClassRequest + {class_code, term_id}>`. FE nhóm theo Q07 Locked để có cả học phần chưa chọn lớp.
- `POST /student/class-requests` nhận {course_request_id,class_id}, `PATCH /student/class-requests/{id}` nhận {class_id}, trả ClassRequest. DELETE cùng URL chỉ khi Selected. Hết class_reg_end, FastAPI chốt theo selected_at, id tăng dần, giữ Selected nếu hết chỗ. POST và PATCH trả 409 SCHEDULE_CONFLICT nếu trùng lớp nháp khác hoặc enrollment chưa Dropped cùng kỳ.
- `GET /lecturer/classes` nhận is_current=true|false, term_id?, q?, limit, offset. Trả `Page<Assignment>` gồm cả lớp trống của người gọi. `GET /lecturer/classes/{id}/students` trả `Page<RosterRow>`, theo §5 Q09. Không lấy nháp. Sĩ số vẫn tính Dropped theo BR-15.
- `PATCH /lecturer/enrollments/{id}/grade` nhận ít nhất một trong progress_score?, final_score? (0–10, tối đa hai chữ số thập phân, null xóa, bỏ qua giữ nguyên). Từ chối letter_grade từ client. `POST /lecturer/enrollments/{id}/complete` không body. Cả hai trả Enrollment sau ghi. 403 FORBIDDEN nếu không phụ trách lớp, 409 GRADE_INCOMPLETE khi thiếu điểm, 409 ENROLLMENT_COMPLETED khi sửa điểm đã chốt. Complete lặp trả enrollment cũ sau kiểm tra quyền.

~~~text
ClassRequest = Request + {course_request_id, class_id}
Enrollment = Grades + {id, class_request_id, status}
Assignment = {id, class_code, offering_id, course_code, title, term_id, academic_year,
              semester, is_current: bool, room, day_of_week, start_time, end_time,
              capacity, enrolled_count, status}
RosterRow = Grades + {enrollment_id, student_id, student_code, full_name, email, status}
~~~

Khánh bàn giao `vw_ClassOccupancy`, `sp_LockClassRequest` với OUTPUT enrollment ID, `fn_GetLecturerClasses`, `fn_CalcWeightedScore`, `fn_ScoreToLetterGrade` và `trg_StudentEnrollments_CalcLetterGrade`. Trigger AFTER INSERT, UPDATE xử lý toàn bộ inserted, guard UPDATE(progress_score) OR UPDATE(final_score) và TRIGGER_NESTLEVEL() > 1. Thiếu một điểm đặt chữ NULL. Giữ đủ độ chính xác trước khi so ngưỡng. Kiểm tra quyền khi ghi điểm. Đọc trọng số cố định từ Courses, kể cả khi học kỳ đã kết thúc. CK_StudentEnrollments_Completed chạy trước AFTER, luôn lưu điểm trước khi Complete. Test multi-row và biên ngưỡng. Mở rộng test tranh chỗ cuối đã có, giữ kiểm tra rollback và lock lặp.

## 6. Tự chốt đăng ký đã tích hợp

- Tân đã cập nhật cả hai module đăng ký theo quyết định mới. Không khôi phục hai route POST khóa thủ công hoặc các nút Lock khi ghép nhánh. FastAPI khởi chạy registration/confirmation/worker.py qua lifespan trong backend/app/main.py.
- Student chọn môn ở Course offerings. Course requests dùng để xem, tìm và bỏ lựa chọn. Backend khóa dòng Student, kiểm tra quyền và kiểm tra lại thời hạn trước khi ghi. Điều kiện là is_current=1 và start ≤ SYSUTCDATETIME() < end. Ngoài hạn, các thao tác ghi của Student trả 409 REGISTRATION_CLOSED. Hai mốc NULL đóng đợt mà không kích hoạt tự chốt.
- Worker quét khi khởi động và chờ 10 giây sau mỗi lượt. sp_getapplock giới hạn một tiến trình điều phối trên mỗi DB. Chỉ xử lý kỳ hiện tại. Giữ kỳ này đến khi chốt xong, kể cả khi cần chạy bù sau thời gian FastAPI ngừng hoạt động.
- Hết đợt học phần, mỗi Student được chốt theo kỳ trong một transaction. Nếu có lựa chọn không hợp lệ, cả nhóm của Student đó vẫn Selected. Dù hai cửa sổ chồng nhau, chỉ chọn lớp sau khi môn Locked. Nên để class_reg_end đủ muộn sau course_reg_end để sinh viên có thời gian chọn lớp.
- Hết đợt lớp, xét selected_at rồi id tăng dần. Đổi lớp cập nhật selected_at. Mỗi lần chốt kiểm tra lại điều kiện trong transaction, chuyển request sang Locked và tạo đúng một enrollment Verified. Lớp đầy giữ Selected, chưa có enrollment. Lượt sau tiếp tục xét các nháp trong kỳ hiện tại. Không tự mở lại bản ghi đã đóng.
- Khi thay service bằng stored procedure, giữ thứ tự ưu tiên, khóa Student và lớp, kiểm tra lịch và tính nguyên tử. Không dùng điều kiện cửa sổ đang mở của Student cho thao tác tự chốt sau hạn.

## 7. Kiểm tra trước khi ghép nhánh

- Kiểm tra OpenAPI và chạy [bộ test nền](../README.md) trên CEM_Courses_Test trống. Hai test deadline kiểm tra tự chốt, trùng lịch, chỗ cuối, quét lặp và khóa điều phối qua hai connection.
- Chạy [bộ kiểm thử đồng thời](CLASS_REGISTRATION.md) riêng trên CEM_Registration_Test có schema mới. Không dùng DB cũ thiếu is_current hoặc các cột thời gian.
- Backend đã chặn vượt 25 tín chỉ khi chọn và khi chốt. Các API danh bạ, lớp giảng dạy, roster và ghi điểm ở mục 3 và 5 đã có trong OpenAPI.


### Frontend contract for PR #28 after review

For Student/Lecturer, the Email to send field submits top-level personal_email.
It is used only as the SMTP recipient for that creation attempt. It is never saved
in a profile/database or returned in the response. Database schema is unchanged
and no migration is required. Response email is the generated login address.
Student/Lecturer omit email, password and profile codes. Manager retains its
email/password contract. Show student_code and lecturer_code as read-only on edit.
Omit both from PATCH, including unchanged or null values, to avoid 422 INVALID_INPUT.
Manager codes remain editable. The frontend owner must update frontend/shared/accounts.js labels
and role-specific payloads before integration. The old Student/Lecturer form
payload returns 422. SMTP failure after commit leaves the account created and is
logged using the account ID, without recipient or password.
