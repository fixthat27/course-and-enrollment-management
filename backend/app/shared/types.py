from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, Field

from app.shared.utils import as_utc


MAX_SQL_INT = 2_147_483_647


QueryId = Annotated[int, Field(gt=0, le=MAX_SQL_INT)]


BodyId = Annotated[int, Field(strict=True, gt=0, le=MAX_SQL_INT)]


ListSort = Literal["department", "name", "code"]


EnrollmentStatus = Literal["Verified", "Studying", "Completed", "Dropped"]


UtcDateTime = Annotated[datetime, AfterValidator(as_utc)]
