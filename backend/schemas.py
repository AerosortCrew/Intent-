
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str

    class Config:
        from_attributes = True

class GoalRequest(BaseModel):
    goal: str = Field(min_length=5, max_length=2000)



class MasterCommandRequest(BaseModel):
    app_id: str = Field(min_length=2, max_length=40)
    action: str = Field(min_length=2, max_length=40)
    query: str = Field(min_length=1, max_length=500)



class MasterAskRequest(BaseModel):
    message: str = Field(min_length=2, max_length=1000)


class GoogleDocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(default="", max_length=30000)


class GooglePresentationCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class WorkspaceChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2000)
