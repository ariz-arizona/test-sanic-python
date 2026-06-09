import pytest


@pytest.mark.asyncio
async def test_regular_user_me_endpoint(test_user_data, user_token, sanic_client):
    """Тест /me для обычного пользователя."""
    headers = {"Authorization": f"Bearer {user_token}"}
    _, response = await sanic_client.get("/auth/me", headers=headers)
    
    assert response.status == 200
    assert response.json["full_name"] == test_user_data["username"]
    assert response.json.get("is_admin") == False


@pytest.mark.asyncio
async def test_admin_user_me_endpoint(test_admin_data, admin_token, sanic_client):
    """Тест /me для администратора."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    _, response = await sanic_client.get("/auth/me", headers=headers)
    
    assert response.status == 200
    assert response.json["full_name"] == test_admin_data["username"]
    assert response.json.get("is_admin") == True


@pytest.mark.asyncio
async def test_me_endpoint_without_token(sanic_client):
    """Тест /me без токена (должен вернуть 401)."""
    _, response = await sanic_client.get("/auth/me")
    
    assert response.status == 401


@pytest.mark.asyncio
async def test_me_endpoint_with_invalid_token(sanic_client):
    """Тест /me с неверным токеном."""
    headers = {"Authorization": "Bearer invalid_token_123"}
    _, response = await sanic_client.get("/auth/me", headers=headers)
    
    assert response.status in [401, 403]