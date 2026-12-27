# Bàn giao Khánh ngày 27/12/2026

Nhánh `feat/lecturer-grading` từ `7de54f0`. Trạng thái Partial theo [bàn giao](../INTEGRATION_HANDOFF.md) mục 1, 2, 5–7. Phạm vi FR-08/09/11, BR-12–19, Q07/Q09.

## Tích hợp

- Tân giữ registry hiện tại. Router enrollment đã đăng ký cả ba API legacy và bốn API Lecturer. Portal gửi thêm sort nên danh sách lớp hỗ trợ department, name và code. Tìm literal theo mã lớp, mã môn, tên môn hoặc mã kỳ. Roster bỏ Dropped theo SRS §5, sĩ số tính cả Dropped. Không thêm route Lock.
- Trí duyệt [patch tìm mã lớp](../patches/khanh-class-search.patch) cho hai file chung. Chạy `git apply --check docs/patches/khanh-class-search.patch` rồi `git apply docs/patches/khanh-class-search.patch` ở root khi tích hợp. Trước khi áp dụng, q của class requests chỉ tìm mã và tên môn. Patch chỉ JOIN lớp khi classes=True và giữ chung điều kiện COUNT, trang dữ liệu. Test dùng CLASS_SEARCH_SQL_TESTS=1.
- DB mới chạy 01–05, 06_functions, 06_functions_khanh, 07_views, 07_views_khanh, 08_procedures_triggers, 08_procedures_triggers_khanh, 09_reports_analytics trong database/script, rồi RBAC của Thịnh khi có. DB cũ cần migration đã duyệt, đủ trọng số và cửa sổ, không chạy lại seed. Triển khai insert_enrollment dùng OUTPUT INTO trước khi bật trigger. Không tính lại dữ liệu lịch sử đã lưu.
- Worker tiếp tục dùng service hiện hành theo selected_at rồi id. Procedure nội bộ `dbo.sp_LockClassRequest @student_id, @class_request_id, @enrollment_id OUTPUT` là phương án SQL riêng, không gọi nối tiếp service. Caller điều phối deadline và thứ tự, retry deadlock bằng transaction mới. Procedure khóa Student rồi lớp và rollback về savepoint nếu transaction ngoài còn ghi được. Khi XACT_STATE()=-1 caller cần rollback toàn bộ.
- Thịnh kiểm tra quyền đọc TVF và view, đọc dữ liệu roster và cập nhật điểm qua backend theo RBAC. Không cấp quyền gọi procedure trực tiếp cho Student. Chưa xác minh RBAC với tài khoản hạn chế.

## Bằng chứng

Python 3.13, requirements.txt, SQL Server local và ODBC Driver 18. Chạy từ backend.

| Lần chạy | Kết quả |
| --- | --- |
| python -m pytest -q tests/unit | 252 đạt, gồm OpenAPI, Bearer và validation |
| COURSE_SQL_TESTS=1 python -m pytest tests/integration/test_courses_sqlserver.py -q trên CEM_Courses_Test trống | 43 đạt, 2 lỗi test_direct_database_guards tại dòng 699 |
| Cùng bộ courses với fixture tạm nạp thêm ba file SQL Khánh | 43 đạt, cùng 2 lỗi. Hai test deadline đạt |
| Cùng fixture tạm và thay phép đếm của Tân trong bản sao | 45 đạt, chỉ dùng chẩn đoán |
| REGISTRATION_SQL_TESTS=1 python -m pytest tests/integration -k 'not test_courses_sqlserver' -q | 37 đạt, 1 bỏ qua chờ patch, 45 loại vì chạy riêng |
| Cùng bộ đăng ký trên bản sao có patch Trí và CLASS_SEARCH_SQL_TESTS=1 | 38 đạt, 45 loại vì chạy riêng |

CEM_Registration_Test cũ thiếu is_current, cửa sổ và trọng số nên giữ nguyên. Dùng CEM_Khanh_Registration_Test mới, đổi đúng tên DB trong bản sao fixture registration, cài 02–09 gồm SQL Khánh một lần. vw_IntegrityIssues trả 0 dòng ngay sau cài. Test để lại dữ liệu theo quy ước fixture. Đã kiểm tra tranh chỗ cuối, rollback, lock lặp, quét lặp khi trùng selected_at, phân quyền, PATCH thưa, Complete, trọng số kỳ cũ, INSERT và UPDATE nhiều dòng.

Portal trên bản sao có patch, đăng nhập demo4, mở roster, lưu 9.49 và 9.50 cho Demo 9, thấy A (9.496), Complete hiện Completed và ẩn form. Sau nhiều lượt fixture, kỳ 2139 vượt giới hạn API 2100 gây ResponseValidationError ở /terms. Chuyển kỳ hiện tại về seed 2026, demo9 lọc IT3011-01 trong Class requests và thấy hai lớp trên Schedule. Bộ lọc UI và test HTTP q kiểm tra riêng. Kỳ test sau 2100 còn trong DB riêng có thể ảnh hưởng truy vấn toàn bộ kỳ.

## Cần Tân xử lý trước PR

Trong database/script/08_procedures_triggers.sql, trg_Classes_ProtectRegistration dùng COUNT(e.id) sau LEFT JOIN. ODBC trả 8153 khi loại NULL trước khi test nhận THROW 51103. Đề xuất thay riêng biểu thức occupied bằng `COALESCE(SUM(CASE WHEN e.id IS NULL THEN 0 ELSE 1 END),0)`. Đã thử trong bản sao, chưa sửa SQL nền hoặc fixture chung. Repo không có lệnh lint/format riêng.

## Review PR #24 về enrollment Dropped

Theo [review của Tân](https://github.com/fixthat27/course-and-enrollment-management/pull/24#issuecomment-8120506116) và xác nhận của Khánh, PATCH grade và POST complete trả HTTP 409 `ENROLLMENT_DROPPED` cho giảng viên phụ trách. Kiểm tra quyền trước trạng thái để giữ 403 `FORBIDDEN` cho giảng viên khác. Giữ nguyên khóa, sĩ số, roster và Complete lặp.

Trên c90713a, hai test mới đều nhận 200 và DB bị thay đổi. Sau sửa, hai test kiểm tra trực tiếp cả ba trường điểm và status trước và sau mỗi request. Complete dùng bản ghi đã có điểm 10, 9 và A.

- Unit đạt 252 test.
- Registration và grading trên CEM_Khanh_Registration_Test đạt 39 test, bỏ qua 1 test tìm mã lớp chờ patch chung. Bản sao fixture chỉ đổi tên DB test.
- Courses trên CEM_Courses_Test đạt 43 test. Hai lỗi 8153 thay vì 51103 ở test_direct_database_guards trùng khớp baseline trước sửa.
