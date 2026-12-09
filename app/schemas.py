from pydantic import BaseModel,Field,ConfigDict
from datetime import datetime

class UserCreate(BaseModel):
    username: str = Field(..., min_length=2, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, max_length=32, description="密码")


class UserOut(BaseModel):
    id: int
    username: str
    model_config = ConfigDict(from_attributes=True)

class UserPage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[UserOut]

class KnowledgeCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="标题")
    content: str = Field(..., min_length=1, description="内容")


class KnowledgeOut(BaseModel):
    id: int
    title: str
    content: str
    user_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class KnowledgePage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[KnowledgeOut]

class UserRegister(BaseModel):
    username: str = Field(..., min_length=2, max_length=50, description="用户名")
    password: str = Field(..., min_length=6, max_length=32, description="密码")

class UserLogin(BaseModel):
    username: str
    password: str


class UserUpdate(BaseModel):
    username: str = Field(..., min_length=2, max_length=50, description="用户名")


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"