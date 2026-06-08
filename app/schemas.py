from pydantic import BaseModel, EmailStr, ConfigDict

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
