"""Student schedule, history and transcript view on CEM_Registration_Test.

Uses the same disposable database, opt-in flag and committed fixtures as the registration suite.
"""
from app.modules.registration.confirmation.service import lock_class_request, lock_course_requests
from app.modules.registration.course.service import create_course_request
from app.shared.database.transaction import transaction_cursor
from test_course_requests_sqlserver import execute, get
from test_registration_sqlserver import classes, offering, pytestmark, section, term  # noqa: F401


def test_schedule_lists_only_own_confirmed_classes_in_order(term):
    slots = [(1, 3, "07:00", "09:00"), (2, 2, "13:00", "15:00"), (5, 2, "07:00", "09:00"), (6, 4, "07:00", "09:00")]
    requests = {}
    for course, day, start, end in slots:
        parent = offering(term, course)
        create_course_request(9, parent)
        with transaction_cursor() as cursor:
            lecturer = cursor.execute(
                "SELECT MIN(lecturer_id) FROM dbo.LecturersCourseParticipations WHERE course_id = ?", course).fetchval()
        requests[course] = (parent, section(parent, day=day, start=start, end=end, lecturer=lecturer))
    lock_course_requests(9, term)
    enrollments = {}
    with transaction_cursor() as cursor:
        parents = dict(cursor.execute("""
            SELECT offering_id, cr.id FROM dbo.StudentCourseRequests cr
            JOIN dbo.CourseOfferings o ON o.id = cr.offering_id WHERE student_id = 9 AND term_id = ?
        """, term).fetchall())
    for course, (parent, target) in requests.items():
        request = classes.create_class_request(9, parents[parent], target)["id"]
        if course != 6:  # Course 6 stays a draft.
            enrollments[course] = lock_class_request(9, request)["enrollment"]["id"]
    page = get(9, "/schedule", term_id=term)
    assert [item["enrollment_id"] for item in page["items"]] == [enrollments[c] for c in (5, 2, 1)]
    assert (page["items"][0]["day_of_week"], page["items"][0]["start_time"]) == (2, "07:00:00")
    assert page["items"][0]["lecturer_name"]
    execute("UPDATE dbo.StudentEnrollments SET status = 'Dropped' WHERE id = ?", enrollments[2])
    page = get(9, "/schedule", term_id=term, limit=1, offset=1)
    assert page["total"] == 2 and page["items"][0]["enrollment_id"] == enrollments[1]
    assert get(10, "/schedule", term_id=term) == {"items": [], "total": 0, "limit": 20, "offset": 0}
    # The current term is not history.
    assert get(9, "/history", term_id=term)["total"] == 0


def test_history_filters_and_retains_closed_catalog(term):
    # Student 23 has Completed seed grades 0, 9.5, 8.5 and 8 in term 2, whose offerings are all Closed.
    page = get(23, "/history")
    assert page["total"] == 4
    with transaction_cursor() as cursor:
        assert {row[0] for row in cursor.execute("SELECT status FROM dbo.CourseOfferings WHERE term_id = 2")} == {"Closed"}
        locked_at = cursor.execute("SELECT locked_at FROM dbo.StudentClassRequests WHERE id = ?",
                                   page["items"][0]["class_request_id"]).fetchval()
    assert page["items"][0]["registered_at"] == locked_at.isoformat() + "Z"
    zero = get(23, "/history", progress_score="0")
    assert zero["total"] == 1 and zero["items"][0]["final_score"] == 0 and zero["items"][0]["letter_grade"] == "F"
    code = zero["items"][0]["course_code"]
    assert get(23, "/history", course_code=code.lower(), letter_grade="F", term="20252", term_id=2)["total"] == 1
    assert get(23, "/history", letter_grade="A+")["total"] == 1
    assert get(23, "/history", final_score="8.5", letter_grade="A+")["total"] == 0
    assert get(23, "/history", course_title="thực hành")["total"] == 4
    for literal in ("%", "_", "["):
        assert get(23, "/history", course_title=literal)["total"] == 0
    # Student 16 also has records from semester 3 and the seed's first term.
    items = get(16, "/history")["items"]
    keys = [(-r["academic_year"], -r["semester"], r["enrollment_id"]) for r in items]
    assert keys == sorted(keys) and len({r["term_id"] for r in items}) == 3
    assert get(16, "/history", limit=2, offset=4)["items"] == items[4:6]


def test_transcript_view_matches_enrollments_and_seed_integrity(term):
    with transaction_cursor() as cursor:
        listed, stored = cursor.execute("""
            SELECT (SELECT COUNT(*) FROM dbo.vw_StudentTranscript), (SELECT COUNT(*) FROM dbo.StudentEnrollments)
        """).fetchone()
        assert listed == stored
        assert cursor.execute("SELECT * FROM dbo.vw_IntegrityIssues").fetchall() == []
