from pydantic import BaseModel, ConfigDict

class LoginRequest(BaseModel):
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
    is_admin: bool