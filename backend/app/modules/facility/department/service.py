from . import repository
from .schemas import DepartmentCreate, DepartmentUpdate
from app.shared.database.transaction import retry_deadlocks, transaction_cursor
from app.shared.exceptions import CommandError, integrity_errors
from app.shared.validations import validated_payload


def list_page(limit, offset):
    return repository.list_page(limit, offset)


def get_department(department_id):
    return repository.get_department(department_id)


def create_department(payload):
    values = validated_payload(DepartmentCreate, payload)
    with integrity_errors("Department name or email already exists"), transaction_cursor() as cursor:
        return repository.insert(cursor, values)


def update_department(department_id, payload):
    changes = validated_payload(DepartmentUpdate, payload, patch=True)
    with integrity_errors("Department name or email already exists"), transaction_cursor() as cursor:
        return repository.patch(cursor, department_id, changes)


@retry_deadlocks
def delete_department(department_id):
    with integrity_errors(deleting=True), transaction_cursor() as cursor:
        if repository.has_dependents(cursor, department_id):
            raise CommandError("Department is still referenced", "RESOURCE_IN_USE", 409)
        return repository.delete(cursor, department_id)
