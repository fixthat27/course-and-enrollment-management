from pydantic import BaseModel

from app.shared.exceptions import CommandError


def validated_payload(model: type[BaseModel], data, *, patch: bool = False) -> dict:
    """Validate direct service calls as well as HTTP payloads; keep omitted PATCH fields out."""
    values = model.model_validate(data).model_dump(exclude_unset=patch)
    if patch and not values:
        raise CommandError("No fields provided for update")
    return values


def check_explicit_nulls(self):
    """Reject explicit nulls except on fields the database permits clearing."""
    for field in self.model_fields_set - self.nullable_fields:
        if getattr(self, field) is None:
            raise ValueError(f"{field} cannot be null")
    return self


def supplied_columns(fields, changes):
    """Select supplied writable columns, retaining the declared SQL projection order."""
    columns = [field for field in fields if field in changes]
    if not columns:
        raise CommandError("No fields provided for update")
    return columns
