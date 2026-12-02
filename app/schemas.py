from datetime import date, datetime
from typing import Annotated, Literal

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

class taskcreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    title: str
    description: str|None=None
    deadline: TaskDeadline = None
    owner_id:int|None=None
    assignee_id:int|None=None


class useroption(BaseModel):
    id: int
    name: str
    email: EmailStr | None

    model_config = ConfigDict(from_attributes=True)


class currentuserresponse(useroption):
    is_admin: bool
    is_team_leader: bool
    is_super_admin: bool
    bio: str | None = None


class adminuserresponse(currentuserresponse):
    created_at: datetime


class taskresponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str|None=None
    deadline: date|None=None
    completed: bool
    owner_id:int
    assignee_id:int|None=None
    owner:useroption|None=None
    assignee:useroption|None=None
    created_at: datetime
    deadline: date|None=None

class taskupdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    title: str|None=None
    description: str|None=None
    deadline: TaskDeadline = None
    completed: bool|None=None
    assignee_id:int|None=None


class admin_task_create(BaseModel):
    title: str
    description: str|None=None
    deadline: TaskDeadline = None
    assignee_id: int


class admin_task_create_all(BaseModel):
    title: str
    description: str|None=None
    deadline: TaskDeadline = None


class admin_task_assignment(BaseModel):
    assignee_id: int|None=None


class admin_user_role_update(BaseModel):
    role: Literal["team_leader", "member"]

# -----------------
# User
# -----------------

class _NamedUser(BaseModel):
    name: str

    @field_validator("name")
    @classmethod
    def require_full_name(cls, value: str) -> str:
        normalized = " ".join(value.split())
        if len(normalized.split()) < 2:
            raise ValueError("Enter both a first name and a surname.")
        return normalized


class profileupdate(_NamedUser):
    email: EmailStr
    bio: str | None = Field(default=None, max_length=500)

    @field_validator("bio")
    @classmethod
    def normalize_bio(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class passwordchange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class forgotpasswordrequest(BaseModel):
    email: EmailStr


class resetpasswordrequest(BaseModel):
    token: str = Field(min_length=32, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class usercreate(_NamedUser):
    email: EmailStr
    password: str


class userupdate(_NamedUser):
    email: EmailStr
    password: str

class userresponse(BaseModel):
    id:int
    name:str
    email:EmailStr
    created_at:datetime
    tasks:list[taskresponse]=[]

    model_config=ConfigDict(from_attributes=True)

# ------------------

class token(BaseModel):
    access_token: str
    token_type: str