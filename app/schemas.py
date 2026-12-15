from datetime import date, datetime
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


def _validate_task_deadline(value: date | None) -> date | None:
    if value is not None and value < date.today():
        raise ValueError("Deadline cannot be in the past.")
    return value


TaskDeadline = Annotated[date | None, AfterValidator(_validate_task_deadline)]
TaskPriority = Literal["low", "medium", "high"]

class TaskCreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    title: str
    description: str|None=None
    deadline: TaskDeadline = None
    priority: TaskPriority = "medium"
    owner_id:int|None=None
    assignee_id:int|None=None


class UserOption(BaseModel):
    id: int
    name: str
    email: EmailStr | None

    model_config = ConfigDict(from_attributes=True)


class CurrentUserResponse(UserOption):
    role: Literal["member", "team_leader", "super_admin"]
    bio: str | None = None


class AdminUserResponse(CurrentUserResponse):
    created_at: datetime


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str|None=None
    deadline: date|None=None
    priority: TaskPriority
    completed: bool
    owner_id:int
    assignee_id:int|None=None
    owner:UserOption|None=None
    assignee:UserOption|None=None
    created_at: datetime
    deadline: date|None=None


T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class TaskPaginatedResponse(PaginatedResponse[TaskResponse]):
    completed_count: int
    in_progress_count: int


class UserPaginatedResponse(PaginatedResponse[AdminUserResponse]):
    team_leader_count: int
    member_count: int


class TaskUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    title: str|None=None
    description: str|None=None
    deadline: TaskDeadline = None
    priority: TaskPriority = "medium"
    completed: bool|None=None
    assignee_id:int|None=None


class AdminTaskCreate(BaseModel):
    title: str
    description: str|None=None
    deadline: TaskDeadline = None
    priority: TaskPriority = "medium"
    assignee_id: int


class AdminTaskCreateAll(BaseModel):
    title: str
    description: str|None=None
    deadline: TaskDeadline = None
    priority: TaskPriority = "medium"


class AdminTaskAssignment(BaseModel):
    assignee_id: int|None=None


class AdminUserRoleUpdate(BaseModel):
    role: Literal["team_leader", "member"]

# -----------------
# User
# -----------------

class NamedUser(BaseModel):
    name: str

    @field_validator("name")
    @classmethod
    def require_full_name(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if len(normalized.split()) < 2:
            raise ValueError("Enter both a first name and a surname.")
        return normalized


class ProfileUpdate(NamedUser):
    email: EmailStr
    bio: str | None = Field(default=None, max_length=500)

    @field_validator("bio")
    @classmethod
    def normalize_bio(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=32, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class UserCreate(NamedUser):
    email: EmailStr
    password: str


class UserUpdate(NamedUser):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id:int
    name:str
    email:EmailStr
    created_at:datetime
    tasks:list[TaskResponse]=[]

    model_config=ConfigDict(from_attributes=True)

# ------------------

class Token(BaseModel):
    access_token: str
    token_type: str


# ollama response schema
class AIChatRequest(BaseModel):
    message: str


class AIChatResponse(BaseModel):
    reply: str