"""Translate stored course records to the existing API representations."""

_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def class_detail(record: dict) -> dict:
    """Translate a stored schedule into the field names and types of the existing API."""
    return {
        "id": record["id"],
        "course_offering_id": record["offering_id"],
        "class_code": record["class_code"],
        "lecturer": record["lecturer_name"],
        "room": record["room"],
        "day_of_week": _WEEKDAYS[record["day_of_week"] - 1],
        "start_time": record["start_time"].isoformat(),
        "end_time": record["end_time"].isoformat(),
        "capacity": record["capacity"],
        "status": {"Open": "Active", "Closed": "Inactive"}.get(record["status"], record["status"]),
    }


def weekday_number(name: str) -> int:
    """Map the API weekday name to SQL Server schedule values 1 through 7."""
    return _WEEKDAYS.index(name) + 1


def participation_detail(record: dict) -> dict:
    """Represent one junction-table row in the API's existing list-shaped fields."""
    return {
        "id": record["id"],
        "lecturer": record["lecturer"],
        "course_id": [str(record["course_id"])],
        "course_name": [record["course_name"]],
    }


def literal_pattern(value):
    """Treat SQL Server LIKE metacharacters as ordinary search text."""
    return "%" + value.replace("[", "[[]").replace("%", "[%]").replace("_", "[_]") + "%"


def search_rows(select, columns, q, conditions=()):
    """Combine code-owned predicates with a parameterized literal substring query."""
    clauses = list(conditions)
    params = []
    if q:
        clauses.append("(" + " OR ".join(f"LOWER({column}) LIKE LOWER(?)" for column in columns) + ")")
        params = [literal_pattern(q)] * len(columns)
    return select + (" WHERE " + " AND ".join(clauses) if clauses else ""), params
