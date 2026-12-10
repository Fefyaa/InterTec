from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

UserRole = Literal["operator", "admin"]
TaskStatus = Literal["open", "in_progress", "done"]
TaskPriority = Literal["low", "medium", "high"]

_EMAIL = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
_COLOR = r"^#[0-9A-Fa-f]{6}$"


class WriteModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UserCreate(WriteModel):
    email: str = Field(min_length=3, max_length=255, pattern=_EMAIL)
    display_name: str = Field(min_length=1, max_length=255)
    role: UserRole = "operator"


class UserUpdate(WriteModel):
    email: str | None = Field(
        default=None, min_length=3, max_length=255, pattern=_EMAIL
    )
    display_name: str | None = Field(default=None, min_length=1, max_length=255)
    role: UserRole | None = None


class UserRead(ReadModel):
    id: int
    email: str
    display_name: str
    role: str
    created_at: datetime


class ProjectCreate(WriteModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None


class ProjectUpdate(WriteModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None


class ProjectRead(ReadModel):
    id: int
    name: str
    description: str | None
    created_at: datetime


class LabelCreate(WriteModel):
    name: str = Field(min_length=1, max_length=64)
    color: str = Field(default="#6b7280", min_length=7, max_length=7, pattern=_COLOR)


class LabelUpdate(WriteModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    color: str | None = Field(
        default=None,
        min_length=7,
        max_length=7,
        pattern=_COLOR,
    )


class LabelRead(ReadModel):
    id: int
    name: str
    color: str


class TaskCreate(WriteModel):
    project_id: int
    assignee_id: int | None = None
    label_id: int | None = None
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus = "open"
    priority: TaskPriority = "medium"


class TaskUpdate(WriteModel):
    project_id: int | None = None
    assignee_id: int | None = None
    label_id: int | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None


class TaskRead(ReadModel):
    id: int
    project_id: int
    assignee_id: int | None
    label_id: int | None
    title: str
    description: str | None
    status: str
    priority: str
    created_at: datetime
    updated_at: datetime


class CommentCreate(WriteModel):
    task_id: int
    author_id: int
    body: str = Field(min_length=1)


class CommentUpdate(WriteModel):
    task_id: int | None = None
    author_id: int | None = None
    body: str | None = Field(default=None, min_length=1)


class CommentRead(ReadModel):
    id: int
    task_id: int
    author_id: int
    body: str
    created_at: datetime
