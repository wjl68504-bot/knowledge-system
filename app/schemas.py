from pydantic import BaseModel,Field,ConfigDict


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