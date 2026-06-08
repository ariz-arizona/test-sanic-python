from pydantic import BaseModel, Field
from typing import Optional

# Модель для ответа (без пароля) - исправляем дубликат
class UserResponse(BaseModel):
    id: int
    email: str
    full_name: Optional[str] = None
    is_admin: bool

    class Config:
        from_attributes = True

# Модель для регистрации / создания пользователя
class UserCreateRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None
    is_admin: bool = False

# Модель для обновления (все поля опциональны)
class UserUpdateRequest(BaseModel):
    email: Optional[str] = None
    full_name: Optional[str] = None
    is_admin: Optional[bool] = None