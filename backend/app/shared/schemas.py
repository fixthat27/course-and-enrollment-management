from typing import Annotated, ClassVar, Literal

from pydantic import BaseModel, Field, model_validator

from app.shared.validations import check_explicit_nulls


CourseCode = Annotated[str, Field(min_length=1, max_length=10)]
Title = Annotated[str, Field(min_length=1, max_length=255)]
CourseStatus = Literal["Active", "Inactive"]


class PatchModel(BaseModel):
    """Base PATCH contract distinguishing omitted fields from explicitly supplied nulls."""

    nullable_fields: ClassVar[frozenset[str]] = frozenset()

    check_explicit_nulls = model_validator(mode="after")(check_explicit_nulls)
