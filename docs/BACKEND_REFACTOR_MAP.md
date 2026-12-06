# Bảng ánh xạ refactor backend

Đường dẫn tính từ `backend/app/`. Các method và validator của DTO đi cùng class trừ phần kiểm tra nghiệp vụ tách sang `validations.py`. Các lệnh ghi có nhiều bước giữ transaction ở service và tách câu SQL sang repository cùng chức năng. `api.py` tiếp nhận việc lắp router từ các package cũ.

| File gốc | Class, hàm hoặc hằng số | File đích |
| --- | --- | --- |
| `api.py` | `api_router` | `api.py` |
| `core/config.py` | `DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_DRIVER`, `DB_TRUST_SERVER_CERTIFICATE`, `DB_WINDOWS_AUTH`, `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` | `shared/config.py` |
| `core/exceptions.py` | `AppError` | `shared/exceptions.py` |
| `core/exceptions.py` | `NotFoundError`, `ForbiddenError` | `modules/enrollment/exceptions.py` |
| `core/exceptions.py` | `UserNotFoundError`, `AuthError`, `EmailAlreadyExistsError` | `modules/identity/exceptions.py` |
| `core/http_errors.py` | `error_response` | `shared/http_errors.py` |
| `core/security.py` | `password_hash`, `hash_password`, `verify_password` | `shared/utils.py` |
| `core/security.py` | `create_access_token`, `decode_access_token` | `modules/identity/auth/tokens.py` |
| `database/connection.py` | `get_connection` | `shared/database/connection.py` |
| `database/errors.py` | `is_unique_violation`, `is_reference_or_check_violation` | `shared/database/errors.py` |
| `database/rows.py` | `fetch_one_dict`, `fetch_all_dicts` | `shared/database/rows.py` |
| `database/transaction.py` | `transaction` | `shared/database/transaction.py` |
| `main.py` | `app`, `health_check` | `main.py` |
| `modules/courses/catalog/repository.py` | `_COURSE_FIELDS`, `_COURSE_SELECT`, `get_all_courses`, `get_courses_by_status`, `get_course_by_id`, `create_course`, `update_course`, `delete_course` | `modules/courses/catalog/repository.py` |
| `modules/courses/catalog/router.py` | `router`, `get_courses`, `get_course`, `create_course`, `update_course`, `delete_course` | `modules/courses/catalog/router.py` |
| `modules/courses/catalog/schemas.py` | `Description`, `Credits`, `CourseBase`, `CourseCreate`, `CourseUpdate`, `CourseResponse` | `modules/courses/catalog/schemas.py` |
| `modules/courses/catalog/service.py` | `list_courses`, `get_course`, `create_course`, `update_course`, `delete_course`, `get_courses_by_department`, `get_course_by_lecturer` | `modules/courses/catalog/service.py` |
| `modules/courses/classes/repository.py` | `_CLASS_SELECT`, `get_classes_by_offering_id`, `get_course_class_by_id`, `_CLASS_FIELDS`, `_read_class_detail`, `delete_course_class` | `modules/courses/class/repository.py` |
| `modules/courses/classes/repository.py` | `_check_assignment`, `_class_values`, `create_course_class`, `_check_class_changes`, `update_course_class` | `modules/courses/class/service.py` |
| `modules/courses/classes/router.py` | `router`, `get_course_class`, `create_course_class`, `update_course_class`, `delete_course_class` | `modules/courses/class/router.py` |
| `modules/courses/classes/schemas.py` | `Weekday`, `ClockTime`, `Room`, `Capacity`, `CourseClassBase`, `CourseClassCreate`, `CourseClassUpdate`, `CourseClassResponse` | `modules/courses/class/schemas.py` |
| `modules/courses/classes/service.py` | `list_classes_by_offering`, `get_course_class`, `create_course_class`, `update_course_class`, `delete_course_class` | `modules/courses/class/service.py` |
| `modules/courses/offerings/repository.py` | `_OFFERING_SELECT`, `get_all_course_offerings`, `get_offerings_by_term`, `get_course_offering_by_id`, `delete_course_offering` | `modules/courses/offerings/repository.py` |
| `modules/courses/offerings/repository.py` | `create_course_offering`, `update_course_offering` | `modules/courses/offerings/service.py` |
| `modules/courses/offerings/router.py` | `router`, `list_course_offerings`, `get_course_offering`, `create_course_offering`, `update_course_offering`, `delete_course_offering` | `modules/courses/offerings/router.py` |
| `modules/courses/offerings/schemas.py` | `OfferingStatus`, `CourseOfferingBase`, `CourseOfferingCreate`, `CourseOfferingUpdate`, `CourseOfferingResponse` | `modules/courses/offerings/schemas.py` |
| `modules/courses/offerings/service.py` | `list_course_offerings`, `list_offerings_by_term`, `get_course_offering`, `create_course_offering`, `update_course_offering`, `delete_course_offering` | `modules/courses/offerings/service.py` |
| `modules/courses/participations/repository.py` | `_PARTICIPATION_SELECT`, `get_lecturer_course_participation_by_id`, `_lock_participation` | `modules/courses/participation/repository.py` |
| `modules/courses/participations/repository.py` | `_course_ids`, `create_lecturer_course_participation`, `update_lecturer_course_participation`, `_check_participation_unused`, `delete_lecturer_course_participation` | `modules/courses/participation/service.py` |
| `modules/courses/participations/router.py` | `router`, `get_lecturer_course_participation`, `create_lecturer_course_participation`, `update_lecturer_course_participation`, `delete_lecturer_course_participation` | `modules/courses/participation/router.py` |
| `modules/courses/participations/schemas.py` | `LecturerCourseParticipationsBase`, `LecturerCourseParticipationCreate`, `LecturerCourseParticipationResponse` | `modules/courses/participation/schemas.py` |
| `modules/courses/participations/service.py` | `get_lecturer_course_participation`, `create_lecturer_course_participation`, `update_lecturer_course_participation`, `delete_lecturer_course_participation` | `modules/courses/participation/service.py` |
| `modules/courses/shared/http.py` | `require_found`, `command_errors` | `shared/http.py` |
| `modules/courses/shared/repository.py` | `fetch_all`, `fetch_one`, `update_row`, `delete_row` | `shared/repository.py` |
| `modules/courses/shared/repository.py` | `lecturer_by_name` | `modules/courses/repository.py` |
| `modules/courses/shared/repository.py` | `active_lecturer_id` | `modules/courses/validations.py` |
| `modules/courses/shared/schemas.py` | `CourseCode`, `Title`, `CourseStatus`, `PatchModel` | `shared/schemas.py` |
| `modules/courses/shared/service.py` | `validated_payload` | `shared/validations.py` |
| `modules/courses/shared/service.py` | `integrity_errors` | `shared/exceptions.py` |
| `modules/courses/terms/repository.py` | `get_all_terms`, `get_term_by_id`, `create_term`, `update_term`, `delete_term` | `modules/facility/term/repository.py` |
| `modules/courses/terms/router.py` | `router`, `get_term` | `modules/facility/term/router.py` |
| `modules/courses/terms/schemas.py` | `AcademicYear`, `Semester`, `TermBase`, `TermUpdate` | `modules/facility/term/schemas.py` |
| `modules/courses/terms/service.py` | `list_terms`, `get_term`, `create_term`, `update_term`, `delete_term` | `modules/facility/term/service.py` |
| `modules/identity/dependencies.py` | `security_bearer`, `get_current_user`, `require_roles` | `modules/identity/auth/dependencies.py` |
| `modules/identity/repository.py` | `PROFILES`, `USER_COLUMNS`, `_profile`, `_get`, `get_user_by_id`, `get_user_by_email`, `get_all_users`, `create_user`, `update_user` | `modules/identity/manage_user/repository.py` (các truy vấn riêng), `modules/identity/manage_user/service.py` (transaction) | |
| `modules/identity/router.py` | `IdentityRoute` | `modules/identity/http.py` |
| `modules/identity/router.py` | `auth_router`, `login`, `me` | `modules/identity/auth/router.py` |
| `modules/identity/router.py` | `users_router`, `manager_router`, `list_users`, `legacy_list_users`, `get_user`, `create_user`, `update_user` | `modules/identity/manage_user/router.py` |
| `modules/identity/schemas.py` | `Role`, `AccountStatus`, `Profile`, `UserCreate`, `UserUpdate`, `UserResponse`, `UserFilterQuery`, `UserListResponse`, `UserRegister`, `UserUpdateRequest` | `modules/identity/manage_user/schemas.py` |
| `modules/identity/schemas.py` | `InputModel` | `modules/identity/schemas.py` |
| `modules/identity/schemas.py` | `LoginRequest`, `Token`, `LoginResponse` | `modules/identity/auth/schemas.py` |
| `modules/identity/schemas.py` | `PROFILE_FIELDS`, `validate_profile_fields` | `modules/identity/validations.py` |
| `modules/identity/service.py` | `IdentityError`, `_integrity_error` | `modules/identity/exceptions.py` |
| `modules/identity/service.py` | `authenticate_user` | `modules/identity/auth/service.py` |
| `modules/identity/service.py` | `get_current_user_by_email`, `get_current_user`, `list_users`, `find_user`, `create_user`, `update_user` | `modules/identity/manage_user/service.py` |
| `modules/identity/service.py` | `_validate_dates` | `modules/identity/validations.py` |
| `modules/registration/repository.py` | `get_account`, `get_student_profile`, `get_offering`, `get_owned_course_request`, `get_course_request_for_class`, `get_class_request`, `get_class`, `get_enrollments_for_requests`, `count_class_enrollments`, `_CLASS_OUTPUT`, `list_requests` | `modules/registration/repository.py` |
| `modules/registration/repository.py` | `course_request_exists`, `insert_course_request`, `course_request_has_dependents`, `delete_course_request` | `modules/registration/course/repository.py` |
| `modules/registration/repository.py` | `term_exists`, `_TERM_SELECTION`, `get_selected_course_requests`, `lock_selected_course_requests`, `lock_class_request`, `insert_enrollment` | `modules/registration/confirmation/repository.py` |
| `modules/registration/repository.py` | `insert_class_request`, `replace_class_request`, `delete_class_request` | `modules/registration/class/repository.py` |
| `modules/registration/router.py` | `logger`, `RegistrationRoute`, `_student_id`, `StudentId`, `RequestId`, `Filters`, `router` | `modules/registration/http.py` |
| `modules/registration/router.py` | `list_course_requests`, `create_course_request`, `delete_course_request` | `modules/registration/course/router.py` |
| `modules/registration/router.py` | `lock_course_requests`, `lock_class_request` | `modules/registration/confirmation/router.py` |
| `modules/registration/router.py` | `list_class_requests`, `create_class_request`, `replace_class_request`, `delete_class_request` | `modules/registration/class/router.py` |
| `modules/registration/schemas.py` | `MAX_SQL_INT`, `QueryId`, `BodyId`, `EnrollmentStatus`, `UtcDateTime` | `shared/types.py` |
| `modules/registration/schemas.py` | `RequestStatus`, `RegistrationInput`, `RegistrationFilterQuery`, `RequestResponse`, `ClassRequestResponse`, `PageResponse`, `ErrorDetail`, `ErrorResponse` | `modules/registration/schemas.py` |
| `modules/registration/schemas.py` | `_as_utc` | `shared/utils.py` |
| `modules/registration/schemas.py` | `CourseRequestCreate`, `CourseRequestResponse`, `CourseRequestListItem`, `CourseRequestListResponse` | `modules/registration/course/schemas.py` |
| `modules/registration/schemas.py` | `CourseRequestLock`, `CourseRequestLockResponse`, `EnrollmentResponse`, `ClassRequestLockResponse` | `modules/registration/confirmation/schemas.py` |
| `modules/registration/schemas.py` | `ClassRequestCreate`, `ClassRequestUpdate`, `ClassRequestListItem`, `ClassRequestListResponse` | `modules/registration/class/schemas.py` |
| `modules/registration/service.py` | `logger`, `RegistrationError`, `_duplicate_selection`, `_not_found`, `_integrity_error`, `_delete_request` | `modules/registration/exceptions.py` |
| `modules/registration/service.py` | `require_active_student`, `_check_offering_eligibility`, `_check_selected`, `_check_lock_timestamps`, `_validate_progress`, `_check_class_offering` | `modules/registration/validations.py` |
| `modules/registration/service.py` | `_check_student`, `_student_write`, `_owned_course_request`, `_list_requests`, `_class_request`, `_existing_enrollment`, `_owned_class_context`, `_check_class_availability`, `_parent_offering`, `_get_selected_class_context` | `modules/registration/service.py` |
| `modules/registration/service.py` | `_retry_deadlocks` | `shared/database/transaction.py` |
| `modules/registration/service.py` | `list_course_requests`, `create_course_request`, `delete_course_request` | `modules/registration/course/service.py` |
| `modules/registration/service.py` | `list_class_requests`, `create_class_request`, `replace_class_request`, `delete_class_request` | `modules/registration/class/service.py` |
| `modules/registration/service.py` | `lock_course_requests`, `lock_class_request` | `modules/registration/confirmation/service.py` |
| `modules/student_enrollments/repository.py` | `_BASE_SELECT`, `get_enrollments`, `get_enrollment_by_id` | `modules/enrollment/repository.py` |
| `modules/student_enrollments/router.py` | `router`, `get_enrollments`, `get_my_enrollments`, `get_enrollment` | `modules/enrollment/router.py` |
| `modules/student_enrollments/schemas.py` | `StudentEnrollmentResponse`, `_PaginationQuery`, `StudentEnrollmentFilterQuery`, `MyEnrollmentFilterQuery` | `modules/enrollment/schemas.py` |
| `modules/student_enrollments/service.py` | `list_enrollments`, `list_my_enrollments`, `get_enrollment` | `modules/enrollment/service.py` |
| `modules/student_enrollments/service.py` | `_role_of` | `modules/enrollment/validations.py` |
| `modules/student_enrollments/router.py` | `EnrollmentRoute` | `modules/enrollment/http.py` |
| `modules/student_enrollments/schemas.py` | `EnrollmentStatus` | `shared/types.py` |
| `modules/courses/classes/repository.py` | `_WEEKDAYS`, `_class_detail` | `modules/courses/utils.py` |
| `modules/courses/participations/repository.py` | `_participation_detail` | `modules/courses/utils.py` |

Các `__init__.py` cũ đánh dấu package hoặc xuất router. Registry tại `api.py` hiện lắp trực tiếp các router. `identity/schemas.py`, `registration/schemas.py` giữ DTO dùng chung nội bộ domain. Các validator của `UserCreate`, `UserUpdate`, `CourseClassBase`, `LecturerCourseParticipationsBase` và `PatchModel` chuyển sang `validations.py` tương ứng.

## Điểm chờ nhóm chốt

Giữ hợp đồng HTTP đang chạy theo quyết định của nhóm trong lần refactor này. Các lỗi sau đã có ở bản gốc.

| Phạm vi | Mâu thuẫn và ảnh hưởng |
| --- | --- |
| Catalog DTO và bộ lọc | `CourseCreate` yêu cầu `department_name`. Các test dùng `department_id`, `q` và `lecturer_id`. Router hiện nhận `course_code`, `course_title`, `department_name`, `lecturer_name`. Truy vấn lọc giảng viên dùng giá trị tên để so với cột ID. |
| Catalog ghi và tra cứu | Service tham chiếu `get_course_by_code`, `get_courses_by_department`, `get_course_by_lecturer` chưa có trong repository. Phép INSERT dùng `department_id` và PATCH liệt kê `department_name` dù cột lưu trữ là `department_id`. Các đường này cần thống nhất ánh xạ trước khi sửa. |
| Offering | DTO và list dùng `course_code`, `course_name`, `term`. Lệnh tạo, cập nhật quan hệ và truy vấn chi tiết dùng `course_id`, `term_id`. Payload đúng OpenAPI vẫn có thể lỗi khi ghi hoặc đọc chi tiết. |
| Participation và department | Participation hiện liên kết giảng viên với học phần. Department hiện được đọc qua JOIN. Cây thư mục dành chỗ cho nghiệp vụ khoa độc lập khi nhóm duyệt hợp đồng. |
