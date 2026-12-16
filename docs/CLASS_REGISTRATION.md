# Đăng ký lớp học

Phạm vi FR-08, FR-09, BR-12–17, Q04 và Q10 của đặc tả 1.2. Student tự xác nhận từng lớp. Không có bước Manager duyệt hoặc khóa tự động theo ngày.

## Kiểm tra qua UI

1. Dùng Student có course request `Locked` chưa chọn lớp. Mở **Course requests** và chọn **Choose class**. Danh sách hiển thị lịch, giảng viên, phòng và số chỗ tại thời điểm đọc.
2. Chọn **Select**. Request chuyển sang `Selected`, chưa giữ chỗ. Dùng **Change → Switch** để đổi trong cùng offering hoặc **Remove** để bỏ lựa chọn. Course request vẫn khóa.
3. Chọn **Lock class** và xác nhận. Nếu thành công, kiểm tra **History and grades**. Nếu lớp đầy hoặc trùng lịch, lựa chọn vẫn là `Selected`. Tải lại danh sách để chọn lớp khác.
4. Màn hình **Class requests** cũng cho phép đổi, bỏ và khóa các lựa chọn đang ở trạng thái `Selected`.

Seed hiện có một lớp mỗi offering. Request 6–8 có dữ liệu phụ thuộc khi chưa khóa nên có thể bị từ chối do lỗi toàn vẹn. Dùng dữ liệu test độc lập để kiểm tra đổi lớp.

## API

Các đường dẫn dưới đây có tiền tố `/api/v1` và yêu cầu bearer token.

| Thao tác | Endpoint | Dữ liệu |
| --- | --- | --- |
| Lấy offering từ course request của Student | GET /student/course-requests | Lọc theo term_id nếu cần |
| Xem lớp | GET /offerings/{offering_id}/classes | limit mặc định 20, tối đa 100, offset mặc định 0 |
| Chọn | POST /student/class-requests | course_request_id, class_id |
| Đổi | PATCH /student/class-requests/{id} | class_id |
| Bỏ | DELETE /student/class-requests/{id} | 204 khi thành công |
| Xác nhận | POST /student/class-requests/{id}/lock | Không gửi body |

Danh sách lớp theo mục 6.4, trả `items, total, limit, offset`. Student và Lecturer thấy lớp Open trong offering Open của course Active. Manager thấy cả lớp đóng. Lớp chưa có enrollment vẫn xuất hiện. Số chỗ hiển thị bằng capacity trừ số enrollment Verified, Studying và Completed. Quy tắc Dropped chưa chốt. Nếu Dropped quyết định việc còn chỗ, logic ghi hiện tại vẫn trả INTERNAL_ERROR. Không coi số chỗ hiển thị là cam kết đăng ký.

Khi khóa, service giữ khóa Student và dòng lớp trong một transaction, kiểm tra lại điều kiện và lịch trước khi ghi. BR-17 xét các enrollment Verified, Studying và Completed của chính Student trong cùng kỳ và cùng ngày. Hai ca nối tiếp hợp lệ. Thiếu lịch hoặc hai khoảng thời gian giao nhau trả 409 SCHEDULE_CONFLICT. Khóa thành công tạo một enrollment Verified theo DDL hiện tại. Gọi lại trả cùng enrollment, không kiểm tra lại xung đột với chính nó.

## Kiểm thử

Chạy trong thư mục `backend` với các dependency trong `requirements.txt`.

```sh
python -m pytest -q tests/unit
```

Bộ integration cần SQL Server cục bộ, driver ODBC và database test riêng tên `CEM_Registration_Test` đã có schema và seed từ script 02–05. Dùng cấu hình kết nối test của dự án. Các test tạo term riêng, dùng Student 9 và 10, ghi dữ liệu thật và giữ lại dữ liệu để hai connection độc lập nhìn thấy các transaction đã commit. Không dùng database chung. Bộ test không tự tạo hoặc xóa database.

```sh
DB_SERVER=localhost DB_NAME=CEM_Registration_Test REGISTRATION_SQL_TESTS=1 python -m pytest -q tests/integration/test_registration_sqlserver.py
```

Các ca kiểm tra gồm phân trang, đổi và bỏ chọn, rollback, tranh chỗ cuối, khóa lặp, giảm capacity đồng thời, chọn trùng, đổi hoặc bỏ trong lúc khóa, lịch giao nhau, ca nối tiếp, khác ngày và khác kỳ.
