from pydantic import BaseModel,ConfigDict,EmailStr
from datetime import datetime

class taskcreate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    title: str
    description: str|None=None
    owner_id:int


class taskresponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str|None=None
    completed: bool
    owner_id:int
    created_at: datetime

class taskupdate(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    title: str|None=None
    description: str|None=None
    completed: bool|None=None

# -----------------
# User
# -----------------

class usercreate(BaseModel):
    name:str
    email:EmailStr
    password:str

class userupdate(BaseModel):
    name:str
    email:EmailStr
    password:str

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