from pydantic import BaseModel, ConfigDict


class InputModel(BaseModel):
    """Base model for identity request payloads."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
