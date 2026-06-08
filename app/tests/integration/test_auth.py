import pytest
import json
from sanic_testing import TestManager
from main import app
from schemas import LoginRequest, TokenResponse

@pytest.mark.asyncio
async def test_login_returns_token(test_user_data):
    """Тест логина, который должен вернуть токен."""
    
    # Создаём запрос через Pydantic модель
    login_data = LoginRequest(
        email=test_user_data["email"],
        password=test_user_data["password"]
    )
    
    _, login_response = await app.asgi_client.post(
        "/auth/login",
        json=login_data.model_dump()
    )
    
    # Проверяем ответ
    assert login_response.status == 200
    
    # Валидируем ответ через Pydantic модель
    token_response = TokenResponse(**login_response.json)
    
    # Проверяем токен
    assert token_response.token is not None
    assert len(token_response.token) > 0
    assert isinstance(token_response.token, str)
    assert len(token_response.token.split(".")) == 3