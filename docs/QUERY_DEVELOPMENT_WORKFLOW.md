# Modular Feature and Query Development Workflow
*(Modular Monolith Development Workflow)*

This document describes the end-to-end workflow for implementing a data retrieval feature (**Query**) or a data modification operation (**Command**) in the **Course & Enrollment Management** backend.

---

## I. Architecture Overview

Each business domain is encapsulated in its own directory under `backend/app/modules/<module_name>/`. A standard module contains the following components:

```text
backend/app/modules/<module_name>/
├── __init__.py         # Package marker
├── schemas.py          # Data Transfer Objects (DTOs) - Pydantic models
├── repository.py       # Direct database access layer (pyodbc)
├── service.py          # Business logic, validation, and data processing
├── router.py           # HTTP request handling and response generation (FastAPI)
└── dependencies.py     # (Optional) Module-specific authorization and dependencies
```

### Data Flow

**Request flow:**

```text
Client (HTTP Request)
    -> router.py
    -> service.py
    -> repository.py
    -> SQL Server
```

**Response flow:**

```text
SQL Server
    -> repository.py
    -> service.py
    -> router.py
    -> schemas.py (response validation/serialization)
    -> Client (HTTP Response)
```

The router handles HTTP concerns, the service coordinates business rules, and the repository is responsible for database access. Keeping these responsibilities separate makes modules easier to test and maintain.

### Course feature packages

The `courses/` module groups its router, service, repository, and DTOs by feature under `catalog/`, `offerings/`, `class/`, and `participation/`. Catalog owns course definitions. Offerings own the association between a course and a term. Classes own scheduling, capacity, and assignment checks. The `facility/term/` package owns academic years and semesters. Participations own the lecturer–course relationship.

Each course feature router declares its own prefix and Swagger tag, such as `/courses/classes` and `Course Classes`. `app/api.py` registers these routers under `/api/v1`. Import each service, repository, or DTO from its owning feature package. `shared/` holds helpers used by multiple features. Checks that must share a transaction take the caller's cursor, including lecturer lookup during assignment and participation changes.

---

## II. Six-Step Workflow for Implementing a Query Feature

**Running example:** Implement an endpoint that retrieves the list of course classes belonging to a specific course. In this repository, place the query and route under `courses/class/`. The examples below illustrate a proposed query. Its owning feature router is registered in `app/api.py`.

### Step 1: Define the DTOs and API Contract in `schemas.py`

Before writing the database query, define the API contract:

1. **Request parameters:** What does the client provide? For example, path parameters, query parameters, or a request body.
2. **Response format:** Which fields will the API return?
3. **Validation rules:** Which fields are required, and what constraints apply?

```python
# backend/app/modules/courses/class/schemas.py
from datetime import time
from pydantic import BaseModel, ConfigDict, Field


# Response schema for a course class
class CourseClassResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    offering_id: int
    class_code: str
    lecturer_id: int
    lecturer_name: str | None = None
    room: str
    day_of_week: int
    start_time: time
    end_time: time
    capacity: int
    status: str


# Query parameters used to filter the course-class list
class CourseClassFilterQuery(BaseModel):
    status: str | None = Field(
        default=None,
        description="Filter by status: Open, Ongoing, or Closed",
    )
    day_of_week: int | None = Field(
        default=None,
        ge=1,
        le=7,
        description="Filter by day of the week (1-7)",
    )
```

**Guidelines:**

- Use clear and consistent naming conventions:
  - `*Response` for response DTOs.
  - `*Request`, `*Create`, or `*Update` for input DTOs.
  - `*Filter` or `*Query` for filtering parameters.
- `ConfigDict(from_attributes=True)` allows Pydantic to read data from object attributes, which is useful when returning ORM objects. It is not required merely to validate a plain dictionary.
- Keep validation rules close to the API contract. For example, use `ge=1` and `le=7` for a day-of-week value.

---

### Step 2: Implement the Database Query in `repository.py`

The Repository layer has one primary responsibility: communicate with SQL Server through `pyodbc`, execute SQL statements, and return data in a predictable format, such as `dict` or `list[dict]`.

```python
# backend/app/modules/courses/class/repository.py
from app.shared.database.connection import get_connection


def get_classes_by_course_id(
    course_id: int,
    status: str | None = None,
    day_of_week: int | None = None,
) -> list[dict]:
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Use parameterized SQL to prevent SQL injection
        query = """
            SELECT
                cc.id,
                cc.offering_id,
                cc.class_code,
                cc.lecturer_id,
                u.full_name AS lecturer_name,
                cc.room,
                cc.day_of_week,
                cc.start_time,
                cc.end_time,
                cc.capacity,
                cc.status
            FROM dbo.CourseClasses AS cc
            INNER JOIN dbo.CourseOfferings AS co
                ON cc.offering_id = co.id
            LEFT JOIN dbo.Users AS u
                ON cc.lecturer_id = u.id
            WHERE co.course_id = ?
        """

        params = [course_id]

        # Add optional filters using parameter placeholders
        if status is not None:
            query += " AND cc.status = ?"
            params.append(status)

        if day_of_week is not None:
            query += " AND cc.day_of_week = ?"
            params.append(day_of_week)

        query += " ORDER BY cc.day_of_week, cc.start_time;"

        cursor.execute(query, *params)

        # Map column names to their corresponding values
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    finally:
        # Always release database resources
        connection.close()
```

**Guidelines:**

- **Never** interpolate user-provided values directly into SQL, for example:
  `f"WHERE id = {course_id}"`.
- Use parameter placeholders (`?` in `pyodbc`) and pass values separately.
- Always release database resources, including cursors and connections. If the project uses a connection pool, follow the lifecycle rules defined by that connection-management implementation.
- Only add SQL fragments from trusted, predefined application logic. SQL identifiers such as column names cannot be parameterized in the same way as values; if dynamic sorting is required, map client options to an explicit allowlist.
- Prefer applying database filters in SQL rather than retrieving a large result set and filtering it in Python.

---

### Step 3: Implement Business Logic in `service.py`

The Service layer contains the application's **business logic**. Its responsibilities include:

- Validating business preconditions before querying or modifying data. For example, checking whether the requested course exists.
- Coordinating calls to one or more repositories.
- Performing calculations or applying business rules.
- Raising application-level exceptions when a business rule is violated.

```python
# backend/app/modules/courses/class/service.py
from app.modules.courses.catalog import repository as catalog_repository
from . import repository
from .schemas import CourseClassFilterQuery


def list_classes_by_course(
    course_id: int,
    filters: CourseClassFilterQuery,
):
    # 1. Check whether the course exists
    course = catalog_repository.get_course_by_id(course_id)

    if course is None:
        raise ValueError(f"Course with ID {course_id} was not found")

    # 2. Retrieve the course classes using the requested filters
    classes = repository.get_classes_by_course_id(
        course_id=course_id,
        status=filters.status,
        day_of_week=filters.day_of_week,
    )

    return classes
```

**Guidelines:**

- Keep business rules in the service layer rather than placing them in the router or repository.
- The service should not normally raise FastAPI's `HTTPException`. Raise a domain-specific or application-level exception instead; the router or a centralized exception handler can translate it into an HTTP response.
- Avoid catching exceptions only to re-raise them without adding useful context.
- Do not perform filtering in Python when the same filtering can be safely and efficiently performed by the database.

---

### Step 4: Create the HTTP Endpoint in `router.py`

The Router layer handles HTTP-specific responsibilities:

- Declaring the endpoint and HTTP method.
- Receiving path parameters, query parameters, and request bodies.
- Applying authentication and authorization dependencies, such as `get_current_user` or `require_roles`.
- Calling the service layer.
- Returning the response and translating application exceptions into appropriate HTTP status codes.

```python
# backend/app/modules/courses/class/router.py
from fastapi import APIRouter, Depends, HTTPException, Query, status

from . import service
from .schemas import (
    CourseClassFilterQuery,
    CourseClassResponse,
)
from app.modules.identity.auth.dependencies import get_current_user


router = APIRouter(prefix="/courses/classes", tags=["Course Classes"])


@router.get(
    "/by-course/{course_id}",
    response_model=list[CourseClassResponse],
    summary="Get the list of course classes for a course",
)
def get_classes_of_course(
    course_id: int,
    status_filter: str | None = Query(default=None, alias="status"),
    day_of_week: int | None = Query(default=None, ge=1, le=7),
    current_user: dict = Depends(get_current_user),
):
    filters = CourseClassFilterQuery(
        status=status_filter,
        day_of_week=day_of_week,
    )

    try:
        return service.list_classes_by_course(course_id, filters)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
```

**Guidelines:**

- Use the correct HTTP method and response model.
- Apply authentication and authorization explicitly. Authentication (who the user is) and authorization (what the user is allowed to do) are separate concerns.
- Return appropriate HTTP status codes. Do not automatically map every `ValueError` to `404`; use specific exception types or centralized exception handlers when an application has multiple error conditions.
- Keep the router thin. It should not contain SQL statements or substantial business logic.

---

### Step 5: Register the Router in the Application (`api.py` and `main.py`)

After implementing a module, register its router so that clients can access its endpoints.

#### 5.1. Reuse the Existing Feature Router

Add class routes to the router in `backend/app/modules/courses/class/router.py`.

#### 5.2. Register the Router in `backend/app/api.py`

`api.py` acts as the central registry for module routers under the `/api/v1` prefix.

```python
# backend/app/api.py
from fastapi import APIRouter

from app.modules.courses.catalog.router import router as catalog_router
from importlib import import_module

classes_router = import_module("app.modules.courses.class.router").router
from app.modules.courses.offerings.router import router as offerings_router
from app.modules.courses.participation.router import router as participations_router
from app.modules.facility.term.router import router as terms_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(offerings_router)
api_router.include_router(catalog_router)
api_router.include_router(classes_router)
api_router.include_router(participations_router)
api_router.include_router(terms_router)
```

The catalog uses an empty decorator path for its collection at `/api/v1/courses`. Register the offerings collection before the catalog router so its static path takes priority over `/courses/{course_id}`.

#### 5.3. Include the API Router in `backend/app/main.py`

`main.py` should include the central `api_router` once. It should not need to be modified every time a new module router is registered in `api.py`.

```python
# backend/app/main.py
from fastapi import FastAPI
from app.api import api_router


app = FastAPI(
    title="Course Enrollment Management API",
    version="0.1.0",
)

# All registered modules are exposed under /api/v1/...
app.include_router(api_router)
```

#### 5.4. Start the Application and Verify the Endpoint

Open Swagger UI:

```text
http://localhost:8000/docs
```

Verify that the new endpoint appears and test it with valid and invalid inputs.

---

### Step 6: Write Unit Tests in `backend/tests/unit/`

Each new feature should include unit tests. Service-layer unit tests should verify business logic without requiring a live SQL Server connection. Use `unittest.mock.patch` or pytest's `monkeypatch` fixture to mock repository calls.

```python
# backend/tests/unit/test_courses.py
from unittest.mock import patch

import pytest

from importlib import import_module

service = import_module("app.modules.courses.class.service")
CourseClassFilterQuery = import_module("app.modules.courses.class.schemas").CourseClassFilterQuery


def test_list_classes_by_course_not_found():
    # Simulate a repository result in which the course does not exist
    with patch(
        "app.modules.courses.catalog.repository.get_course_by_id",
        return_value=None,
    ):
        with pytest.raises(ValueError, match="was not found"):
            service.list_classes_by_course(
                999,
                CourseClassFilterQuery(),
            )


def test_list_classes_by_course_success():
    fake_course = {"id": 1, "title": "Database Systems"}
    fake_classes = [
        {
            "id": 1,
            "offering_id": 1,
            "class_code": "IT3011-01",
            "day_of_week": 2,
            "status": "Open",
        }
    ]

    with patch(
        "app.modules.courses.catalog.repository.get_course_by_id",
        return_value=fake_course,
    ):
        with patch(
            "app.modules.courses.class.repository.get_classes_by_course_id",
            return_value=fake_classes,
        ):
            result = service.list_classes_by_course(
                1,
                CourseClassFilterQuery(),
            )

            assert len(result) == 1
            assert result[0]["class_code"] == "IT3011-01"
```

Run the test suite from the project root:

```powershell
backend\.venv\Scripts\python -m pytest -v
```

**Recommended test coverage:**

- Successful retrieval with no optional filters.
- Successful retrieval with each supported filter.
- Non-existent course ID.
- Empty result set.
- Invalid query parameters.
- Authorization failures, where access is restricted.
- Repository error handling, tested separately from service business logic.

---

## III. Completion Checklist for a Query Feature

Before creating a Pull Request or handing over the feature, verify the following:

- [ ] **Schema / Contract:** Are request parameters validated? Does the response model match the fields actually returned by the query?
- [ ] **Repository:** Are SQL values parameterized with `?`? Are cursors and connections released reliably? Are joins and filters correct?
- [ ] **Service:** Are required business preconditions checked? Is business logic kept out of the router and repository?
- [ ] **Router:** Is the HTTP method correct? Are `response_model`, status codes, authentication, and authorization configured appropriately?
- [ ] **Router Registration:** Is the module router registered in `app/api.py`? Does the endpoint appear in `/docs`?
- [ ] **Testing:** Have unit tests been added and run? Do all relevant test cases pass?
- [ ] **Error Handling:** Are expected application errors translated into suitable HTTP responses without exposing internal implementation details?
- [ ] **API Behavior:** Have success cases, empty results, invalid inputs, and access-control cases been checked?

---

## IV. Recommended Improvements to the Development Workflow

The following items are recommendations for making the workflow more reliable as the application grows. They are not prerequisites for every small Query endpoint.

### 1. Define a Consistent Exception Strategy

Using `ValueError` for every business failure makes it difficult to distinguish cases such as a missing resource, a duplicate record, or a violated business rule. Consider defining application exceptions such as:

- `NotFoundError` -> HTTP 404
- `ConflictError` -> HTTP 409
- `ValidationError` -> HTTP 422 (or FastAPI's standard request-validation response where appropriate)
- `ForbiddenError` -> HTTP 403

Map these exceptions centrally through FastAPI exception handlers where practical. This avoids repeating `try/except` blocks in every router.

### 2. Add Pagination and Stable Sorting to List Endpoints

List endpoints may eventually return large datasets. Consider supporting:

- `limit` and `offset`, or cursor-based pagination.
- A maximum allowed page size.
- A deterministic `ORDER BY` clause, including a unique tie-breaker where necessary.
- A response structure containing the records and pagination metadata, if required by the frontend.

Do not add pagination automatically to every endpoint; decide based on expected result size and API usage.

### 3. Validate Filters Against Database Constraints and Business Rules

Pydantic can validate basic input types and ranges. The service layer should validate rules that depend on application state, such as whether a course exists or whether a user is allowed to access a resource. Database constraints should remain the final protection for data integrity.

### 4. Add Integration Tests for SQL Queries

Mock-based unit tests verify service behavior, but they do not prove that SQL statements, joins, column names, or database constraints work against the actual SQL Server schema. Add a separate integration-test layer for repository methods, using a dedicated test database or controlled test data.

### 5. Standardize Database Resource Management

Use one consistent database connection-management approach throughout the project. Ensure that cursors and connections are closed even when execution or result conversion fails. If connection pooling is enabled, verify how the project's connection helper manages returned connections.

### 6. Separate Authentication from Authorization

`get_current_user` can establish the identity of the caller. Role- or resource-based rules should be applied separately where required. For example, a student may be allowed to view open course classes but not access lecturer-only or manager-only operations.

### 7. Keep Query and Command Responsibilities Distinct

A Query retrieves data and should not modify application state. A Command creates, updates, or deletes data and must apply the relevant business rules and transaction handling. Keeping these paths distinct makes side effects easier to reason about and test.

### 8. Document the Endpoint Contract

For each endpoint, document its purpose, parameters, authorization requirements, response shape, and expected error responses. FastAPI's `summary`, `description`, response models, and OpenAPI metadata can provide much of this documentation.

---

## V. Important Notes About the Example

- The example assumes that `CourseClasses`, `CourseOfferings`, and `Users` contain the referenced columns and relationships. Confirm these names and foreign-key relationships against the project's actual SQL Server schema before using the query.
- The example uses `ValueError` for brevity. A dedicated exception type is preferable in a larger application.
- The example assumes that the endpoint requires an authenticated user. Whether it also requires a specific role or resource-level permission depends on the application's authorization rules.
