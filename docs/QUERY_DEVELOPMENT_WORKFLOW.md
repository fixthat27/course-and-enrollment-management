# Developing a query or command

Start with the [specification](Course_Enrollment_Management_1.2.md) and the feature's existing tests. Identify the caller, permitted records, response shape and expected failure before changing a route.

## Follow a request

For example, a student selects a class with `POST /api/v1/student/class-requests`. The request contains `course_request_id` and `class_id`. The backend obtains the student identity from the authenticated account.

| Layer | Where to look | Responsibility |
| --- | --- | --- |
| Application | [main.py](../backend/app/main.py), [api.py](../backend/app/api.py) | Start the worker and mount the portal, register routers and API prefixes. |
| HTTP | [Class router](../backend/app/modules/registration/class/router.py) | Resolve identity and permissions, validate inputs and translate domain errors. |
| DTOs | [Class schemas](../backend/app/modules/registration/class/schemas.py) | Define required fields, valid IDs and response types. |
| Service | [Class service](../backend/app/modules/registration/class/service.py) | Verify the open window, owner, locked parent, offering and timetable in a transaction. |
| Data access | [Registration repository](../backend/app/modules/registration/repository.py) | Read and write through the supplied cursor with bound parameters. |
| Confirmation | [Worker](../backend/app/modules/registration/confirmation/worker.py), [service](../backend/app/modules/registration/confirmation/service.py) | Process due requests and recheck constraints before recording an enrollment. |

Selecting a class creates a draft. A successful response does not guarantee a seat. Show the request status and refresh availability from the API.

## Read queries

1. Apply the role and ownership predicates before search, counting and pagination. Keep the count and item queries consistent.
2. Bind values with `?` placeholders. Escape literal LIKE input and map sort options to known SQL expressions. Include a unique tie-breaker.
3. Decide the result grain before joining tables. Aggregate enrollment and request totals separately when necessary. Count a nullable child key after a left join to retain empty classes.
4. Preserve the endpoint's response model. Test empty pages, missing values, ties, invalid filters and unauthorized access.

## Write commands

1. Distinguish omitted PATCH fields from explicit nulls. Reject caller-supplied identity and derived values.
2. Use the existing [transaction helpers](../backend/app/shared/database/transaction.py). Pass one cursor to all checks and writes. Acquire locks in the established order and recheck conditions under lock.
3. Translate expected conflicts using the feature's existing exceptions. Let failures roll back. Read trigger-derived values before building the response.
4. Test duplicate submissions, cross-user access and failures after a partial write. Use two SQL Server connections for competing seat or capacity changes.

## Verify the change

Run the relevant [test suites](../README.md#tests). Compare actual HTTP responses with [OpenAPI](http://localhost:8000/openapi.json). If the portal changes, check the role-specific screen and its failure state. Include the affected FR and BR identifiers and any untested conditions in the handoff.
