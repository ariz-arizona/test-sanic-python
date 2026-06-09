import pytest
import json
from sanic_testing import TestManager
from main import app
from schemas import LoginRequest, TokenResponse

@pytest.mark.asyncio
async def test_login_returns_token(test_user_data, sanic_client):
    """Счастливый путь."""
    login_data = {
        "email": test_user_data["email"],
        "password": test_user_data["password"]
    }
    _, response = await sanic_client.post("/auth/login", json=login_data)
    assert response.status == 200
    assert "token" in response.json

@pytest.mark.asyncio
async def test_login_401_wrong_password(test_user_data, sanic_client):
    """Неверный пароль -> 401."""
    login_data = {
        "email": test_user_data["email"],
        "password": "wrong_password"
    }
    _, response = await sanic_client.post("/auth/login", json=login_data)
    assert response.status == 401

@pytest.mark.asyncio
async def test_login_401_user_not_found(sanic_client):
    """Несуществующий пользователь -> 401."""
    login_data = {
        "email": "nonexistent@example.com",
        "password": "any_password"
    }
    _, response = await sanic_client.post("/auth/login", json=login_data)
    assert response.status == 401

@pytest.mark.asyncio
async def test_login_400_missing_fields(sanic_client):
    """Отсутствуют обязательные поля -> 400."""
    # Только email
    _, response = await sanic_client.post(
        "/auth/login", 
        json={"email": "test@example.com"}
    )
    assert response.status == 400