from datetime import date
from typing import Annotated
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator
from .models import Status

Company = Annotated[str, Field(min_length=1, max_length=120)]
Role = Annotated[str, Field(min_length=1, max_length=160)]
Notes = Annotated[str, Field(max_length=2000)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ApplicationCreate(StrictModel):
    company: Company
    role: Role
    status: Status = Status.SAVED
    source_url: HttpUrl | None = None
    applied_date: date | None = None
    deadline: date | None = None
    follow_up_date: date | None = None
    notes: Notes | None = None


class ApplicationUpdate(StrictModel):
    company: Company | None = None
    role: Role | None = None
    status: Status | None = None
    source_url: HttpUrl | None = None
    applied_date: date | None = None
    deadline: date | None = None
    follow_up_date: date | None = None
    notes: Notes | None = None

    @model_validator(mode="after")
    def required_fields_cannot_be_cleared(self):
        for field in ("company", "role", "status"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self


class ApplicationRead(ApplicationCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    archived: bool
    created_date: date


class ApplicationPage(BaseModel):
    items: list[ApplicationRead]
    total: int
    limit: int
    offset: int


class Summary(BaseModel):
    total_active: int
    total_archived: int
    by_status: dict[str, int]
    follow_ups_due: int
