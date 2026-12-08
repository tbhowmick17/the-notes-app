from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(max_length=10_000)
    model_config = ConfigDict(str_strip_whitespace=True)


class NoteUpdate(NoteCreate):
    """PUT replaces title and content."""
    """TODO: add PATCH for partial Updates"""


class NoteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    content: str
    created_at: datetime
    updated_at: datetime
