from . import service
from .schemas import DepartmentCreate, DepartmentResponse, DepartmentUpdate
from app.shared.http import Page, Paging, RecordId, catalog_router, require_found


router = catalog_router("", "Departments")
manager_router = catalog_router("/manager/departments", "Departments", manager=True)


@router.get("/departments", response_model=Page[DepartmentResponse])
@manager_router.get("", response_model=Page[DepartmentResponse])
def list_departments(page: Paging):
    return service.list_page(*page)


@manager_router.get("/{department_id}", response_model=DepartmentResponse)
def managed_department(department_id: RecordId):
    return require_found(service.get_department(department_id), "Department")


@manager_router.post("", response_model=DepartmentResponse, status_code=201)
def create_department(payload: DepartmentCreate):
    return service.create_department(payload)


@manager_router.patch("/{department_id}", response_model=DepartmentResponse)
def update_department(department_id: RecordId, payload: DepartmentUpdate):
    return require_found(service.update_department(department_id, payload), "Department")


@manager_router.delete("/{department_id}", status_code=204)
def delete_department(department_id: RecordId):
    require_found(service.delete_department(department_id), "Department")
