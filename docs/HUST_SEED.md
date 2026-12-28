# Dữ liệu demo HUST

Bộ seed cho SQL Server dùng khi tạo database mới. Tất cả tài khoản là giả lập. Không chạy trên DB đã có dữ liệu. Không dùng tài khoản mẫu trên môi trường công khai.

## Khởi tạo và kiểm tra

Chạy các script theo [README](../README.md#setup) bằng một phiên SQLCMD với `-I -b -f 65001`. Nếu đã tạo DB test trống riêng, chọn đúng DB bằng `-d` và bỏ qua 01 vì script đó đổi database. Chạy 05 trước khi cài trigger. File 05 dùng một transaction qua nhiều batch, tối đa 500 dòng mỗi lệnh INSERT. Không tách các batch sang nhiều connection. Không cần Python để nạp dữ liệu.

Trước khi mở portal, chạy [kiểm tra seed](../database/tests/hust_seed.sql) trên cùng database. Ví dụ với DB test cục bộ đã nạp đủ 02–10

```powershell
sqlcmd -S .\SQLEXPRESS -E -C -I -b -f 65001 -d CEM_HustSeed_Test_261228 -i database/tests/hust_seed.sql
```

Script kiểm tra toàn vẹn, email, hồ sơ, tín chỉ, lịch, điểm, học lại, sức chứa và tranh chỗ cuối. Các thống kê dưới đây chỉ áp dụng ngay sau khi khởi tạo.

| Bảng | Số dòng | Bảng | Số dòng |
|---|---:|---|---:|
| Departments | 10 | Users | 2.313 |
| Managers | 5 | Lecturers | 108 |
| Students | 2.200 | Terms | 6 |
| Courses | 105 | CourseOfferings | 324 |
| CourseClasses | 540 | LecturersCourseParticipations | 351 |
| StudentCourseRequests | 47.183 | StudentClassRequests | 46.995 |
| StudentEnrollments | 46.990 | | |

Sĩ số 40–150, tối thiểu 95% capacity. Có 150 lớp đầy và 88 lớp còn một chỗ. Sĩ số gồm 5.665 Verified, 2.833 Studying, 37.790 Completed và 702 Dropped. Nháp Selected không chiếm chỗ. Roster đang học có thể ít hơn sĩ số vì loại Dropped.

## Tài khoản và kịch bản

Mật khẩu demo ghi ở đầu [05_data.sql](../database/script/05_data.sql). Student và Lecturer dùng quy tắc của [issued_login_email](../backend/app/modules/identity/manage_user/service.py). Manager dùng tên rút gọn, `.manager` và số thứ tự 5 chữ số trong seed. Khi tạo Manager trên web, người dùng vẫn nhập email.

| Email | Thao tác hoặc kết quả mong đợi |
|---|---|
| ducnm.manager00001@example.com | Xem sáu báo cáo. Chọn 2025.2 để xem xếp hạng 1.754 sinh viên. Kỳ 2026.1 chỉ có một kết quả Completed. |
| minhdd.lecturer.soict00001@example.com | Xem roster 261001, thử nhập điểm cho người chưa hoàn tất. |
| hanhhn.lecturer.sme00087@example.com | Giảng viên Active chưa được phân lớp. |
| annd.student2600001@example.com | Chưa đăng ký. Chọn và bỏ học phần. |
| anhdm.student2500001@example.com | Nháp 261001 và 261056 nối tiếp. Đổi 261056 sang 261002 sẽ trùng lịch. |
| nampd.student2300001@example.com và datnd.student2200001@example.com | Cùng chọn 261003, chỉ còn một chỗ. Khi hết hạn, ưu tiên selected_at rồi id. |
| annd.student2500002@example.com | Trùng họ tên với sinh viên khóa 2026. Nháp 261055 đã hết chỗ. |
| baotq.student2600002@example.com | Đã chọn 25 tín chỉ. Đăng ký thêm phải bị từ chối. |
| minhlh.student2400001@example.com | IT3090 kỳ 2024.2 được 0, học lại kỳ 2025.1 được 10. Có Dropped kỳ hiện tại. |
| phuchm.student2200440@example.com và huypd.lecturer.sme00108@example.com | Tài khoản Inactive, không được đăng nhập. |

Kỳ 2026.1 mở đồng thời hai cửa sổ để demo. Hạn học phần sau 7 ngày, hạn lớp sau 14 ngày tính từ lúc nạp. Dữ liệu Locked có sẵn mô phỏng đợt chốt trước. Năm kỳ cũ từ 2023.2 đến 2025.2 đã đóng. MI4150 Inactive vẫn có lịch sử. Các bản ghi Completed có cả điểm tại ngưỡng BR-19 và ngay dưới ngưỡng. Các bản ghi chưa chấm giữ NULL.

## Nguồn và giới hạn

- [Danh sách Trường và Khoa HUST](https://hust.edu.vn/vi/co-cau-to-chuc-bai-viet/truong-khoa-vien-dao-tao.html) cung cấp tên đơn vị và tên miền tham khảo. Địa chỉ email liên hệ dùng domain ví dụ.
- Đối chiếu mã, tên và tín chỉ với chương trình [Khoa học máy tính](https://soict.hust.edu.vn/wp-content/uploads/Bachelor-Computer-Science-program.pdf), [Kỹ thuật máy tính](https://soict.hust.edu.vn/wp-content/uploads/Bachelor-Computer-Engineering-program.pdf), [Kỹ thuật điện](https://hust.edu.vn/uploads/sys/quality-assurance/2019/04/ee-2-1-2-program-curriculum-in-electrical-engineering.399978.17761.pdf) và [Toán Tin](https://fami.hust.edu.vn/wp-content/uploads/CTDT2009-KS-Toan-Tin.pdf). Các chương trình thuộc nhiều phiên bản, có cả chương trình cũ. Danh mục này không xác nhận môn đang mở tại HUST.
- Giờ học theo [bảng tiết của portal](../frontend/manager/class-periods.js). Kỳ mở môn, deadline, mã lớp, phòng, phân công, đơn vị phụ trách môn, sức chứa, điểm và trọng số là dữ liệu mô phỏng. Mỗi lớp có một buổi mỗi tuần theo DDL.
- [Fixture hồi quy](../backend/tests/integration/catalog_fixture.sql) bảo toàn dữ liệu cũ cho các test có ID, tên môn và lớp trống cố định. Không nạp fixture này cùng seed HUST. [Checklist thuyết trình](../presentation/final/demo.md) dùng bản lưu cũ và tài khoản riêng của bản đó.
