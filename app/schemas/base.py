from pydantic import BaseModel, ConfigDict


class APIBaseModel(BaseModel):
    """
    Shared base class for API request and response schemas.
    """

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        str_strip_whitespace=True,
        validate_default=True,
    )