from pydantic import BaseModel, EmailStr, ConfigDict, Field
from typing import Optional

class LoginRequest(BaseModel):
    # email: EmailStr
    email: str
    password: str

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "user@example.com",
                "password": "secret123"
            }
        }
    )
    
class TokenResponse(BaseModel):
    token: str
    
class UserMeResponse(BaseModel):
    id: int
    email: str
    full_name: str
    
class ErrorResponse(BaseModel):
    description: str
    
class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    
# Модель для ответа (без пароля)
class UserResponse(BaseModel):
    id: int
    # email: EmailStr
    email: str
    full_name: Optional[str] = None
    is_admin: bool

    class Config:
        from_attributes = True  # Позволяет Pydantic читать данные из ORM объектов

# Модель для регистрации / создания пользователя
class UserCreateRequest(BaseModel):
    # email: EmailStr
    email: str
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None
    is_admin: bool = False

# Модель для обновления (все поля опциональны)
class UserUpdateRequest(BaseModel):
    # email: Optional[EmailStr] = None
    email: Optional[str] = None
    full_name: Optional[str] = None
    is_admin: Optional[bool] = None