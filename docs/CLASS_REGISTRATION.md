# Đăng ký lớp học

Phạm vi FR-08, FR-09, BR-12–17, Q04 và Q10 của đặc tả 1.2. FastAPI tự xác nhận khi hết hạn từng đợt, quét lúc khởi động và sau mỗi 10 giây. Cần giữ kỳ hiện tại đến khi chốt xong.

## Kiểm tra qua UI

1. Với [seed HUST](HUST_SEED.md), đăng nhập annd.student2600001@example.com để chọn học phần mới. Đợi hết hạn đăng ký học phần để hệ thống chốt.
2. Để thử ngay, đăng nhập anhdm.student2500001@example.com. Trong **Class requests**, hai nháp IT3011 (261001) và IT3020 (261056) nối tiếp nhau lúc 07:30.
3. Đổi IT3020 sang 261002 để thử lỗi trùng lịch với 261001. Giữ 261056 để thử lịch hợp lệ. Lớp 261055 đã đầy. Lớp 261003 còn một chỗ và có hai nháp của sinh viên khác.
4. Đến hạn lớp, hệ thống xét theo selected_at rồi id tăng dần. Chỉ Locked có enrollment, hết chỗ giữ Selected. Lịch sử theo is_current=0.
5. Backend đăng ký đã kiểm tra cửa sổ và giới hạn 25 tín chỉ. [Bàn giao chức năng và DTO](INTEGRATION_HANDOFF.md) mô tả các điểm cần tích hợp trước khi mở đăng ký thật.

## API

Các đường dẫn dưới đây có tiền tố `/api/v1` và yêu cầu bearer token.

| Thao tác | Endpoint | Dữ liệu |
| --- | --- | --- |
| Lấy offering từ course request của Student | GET /student/course-requests | Lọc theo term_id nếu cần |
| Xem lớp | GET /offerings/{offering_id}/classes | limit mặc định 20, tối đa 100, offset mặc định 0 |
| Chọn | POST /student/class-requests | course_request_id, class_id |
| Đổi | PATCH /student/class-requests/{id} | class_id |
| Bỏ | DELETE /student/class-requests/{id} | 204 khi thành công |

Danh sách lớp theo mục 6.4, trả `items, total, limit, offset`. Student và Lecturer thấy lớp Open trong offering Open của course Active. Manager thấy cả lớp đóng. Lớp chưa có enrollment vẫn xuất hiện. Theo BR-15, số chỗ còn lại bằng capacity trừ tất cả enrollment của lớp, kể cả Dropped và Completed. Khi chọn hoặc đổi sang lớp đã đầy, API trả 409 CLASS_FULL. Nếu đến lúc tự chốt mới hết chỗ, request vẫn Selected, không có enrollment. Số chỗ hiển thị chỉ phản ánh thời điểm đọc.

Khi khóa, service giữ khóa Student và dòng lớp trong một transaction, kiểm tra lại điều kiện và lịch trước khi ghi. Khi chọn hoặc đổi, BR-17 xét cả lựa chọn Selected khác và các enrollment Verified, Studying và Completed của chính Student trong cùng kỳ và cùng ngày. Hai ca nối tiếp hợp lệ. Thiếu lịch hoặc hai khoảng thời gian giao nhau trả 409 SCHEDULE_CONFLICT. Khóa thành công tạo một enrollment Verified theo DDL hiện tại. Quét lại không tạo trùng enrollment, không kiểm tra lại xung đột với chính nó.

## Kiểm thử

Chạy trong thư mục `backend` với các dependency trong `requirements.txt`.

```sh
python -m pytest -q tests/unit
```

Bộ integration cần SQL Server cục bộ, driver ODBC và database test riêng tên `CEM_Registration_Test` đã có schema và seed từ toàn bộ script 02–10 theo thứ tự trong [README](../README.md), gồm cả file của Khánh và Thịnh. Bỏ qua 01 để giữ đúng database test. Thay 05_data.sql bằng [catalog_fixture.sql](../backend/tests/integration/catalog_fixture.sql) vì các test này dùng mã LAB6 và số tín chỉ cố định của bộ dữ liệu cũ. Dùng cấu hình kết nối test của dự án. Các test tạo term riêng, dùng Student 9 và 10, ghi dữ liệu thật và giữ lại dữ liệu để hai connection độc lập nhìn thấy các transaction đã commit. Không dùng database chung. Bộ test không tự tạo hoặc xóa database. Fixture new_term chuyển cờ kỳ hiện tại sang kỳ test mới và mở hai cửa sổ. Không chạy server tự chốt trên DB này trong lúc test.

```sh
DB_SERVER=localhost DB_NAME=CEM_Registration_Test REGISTRATION_SQL_TESTS=1 python -m pytest -q tests/integration/test_registration_sqlserver.py tests/integration/test_course_requests_sqlserver.py tests/integration/test_student_records_sqlserver.py tests/integration/test_class_code_search_sqlserver.py tests/integration/test_lecturer_sqlserver.py
```

Các ca kiểm tra gồm phân trang, đổi và bỏ chọn, rollback, tranh chỗ cuối, khóa lặp, giảm capacity đồng thời, chọn trùng, đổi hoặc bỏ trong lúc khóa, lịch giao nhau, ca nối tiếp, khác ngày và khác kỳ.
