"""Integration contract on the existing rollback-only SQL Server fixture."""
import re

from test_courses_sqlserver import SCRIPTS, authorized_client, db, pytestmark


def test_directory_contract(db):
    cursor = db.cursor()
    for name in ("06_functions_thinh.sql", "07_views_thinh.sql"):
        for batch in re.split(r"(?im)^GO\s*$", (SCRIPTS / name).read_text(encoding="utf-8")):
            if batch.strip():
                cursor.execute(batch)
    cursor.execute("UPDATE dbo.Users SET full_name=N'Đặng Test [%_]' WHERE id IN (4,5)")
    client = authorized_client(9)

    def page(**params):
        response = client.get("/api/v1/lecturers", params=params)
        assert response.status_code == 200, response.text
        return response.json()

    for query in ("Đặng Test", "dang test", "ĐẶNG TEST", "[%_]"):
        result = page(q=query)
        assert result["total"] == 2
        assert len({item["lecturer_code"] for item in result["items"]}) == 2
    assert page(q="dang test", offset=2)["items"] == []
    assert page(q="dang test", offset=2)["total"] == 2
    assert page(q="demo8@example.org")["total"] == 0
    lecturer = next(item for item in page()["items"] if item["courses"])
    assert set(lecturer) == {"lecturer_code", "full_name", "email", "department_name", "courses"}
    for field in ("title", "course_code"):
        assert lecturer in page(q=lecturer["courses"][0][field])["items"]

    # Verify repeat installation and effective access without assigning a real login.
    role_script = (SCRIPTS / "10_security_roles.sql").read_text(encoding="utf-8")
    cursor.execute(role_script)
    cursor.execute(role_script)
    cursor.execute("CREATE USER directory_probe WITHOUT LOGIN")
    cursor.execute("ALTER ROLE cem_directory_reader ADD MEMBER directory_probe")
    cursor.execute("EXECUTE AS USER = 'directory_probe'")
    try:
        assert cursor.execute(
            "SELECT TOP 1 dbo.fn_RemoveVietnameseDiacritics(full_name), courses "
            "FROM dbo.vw_PublicLecturers"
        ).fetchone()
        assert cursor.execute("SELECT HAS_PERMS_BY_NAME('dbo.Users','OBJECT','SELECT')").fetchval() == 0
    finally:
        cursor.execute("REVERT")
