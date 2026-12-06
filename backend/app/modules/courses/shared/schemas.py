"""Validation shared by the existing course DTOs."""

from typing import Annotated, ClassVar, Literal

from pydantic import BaseModel, Field, model_validator


CourseCode = Annotated[str, Field(min_length=1, max_length=10)]
Title = Annotated[str, Field(min_length=1, max_length=255)]
CourseStatus = Literal["Active", "Inactive"]


class PatchModel(BaseModel):
    """Allow omission of fields while rejecting null for non-nullable columns."""

    nullable_fields: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="after")
    def check_explicit_nulls(self):
        """Reject explicit nulls except on fields the database permits clearing."""
        for field in self.model_fields_set - self.nullable_fields:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self
