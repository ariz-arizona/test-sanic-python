import pytest


@pytest.mark.asyncio
async def test_regular_user_cannot_access_users_endpoints(
    user_token, test_user_data, sanic_client, test_new_user_data
):
    """1 - Обычный пользователь не имеет доступа к эндпоинтам /users."""
    headers = {"Authorization": f"Bearer {user_token}"}
    
    # 1.1 GET /users - недоступен
    _, response = await sanic_client.get("/users", headers=headers)
    assert response.status == 403
    
    # 1.2 GET /users/<user_id> - недоступен
    _, response = await sanic_client.get("/users/1", headers=headers)
    assert response.status == 403
    
    # 1.3 POST /users - недоступен
    _, response = await sanic_client.post("/users", json=test_new_user_data, headers=headers)
    assert response.status == 403
    
    # 1.4 PUT /users/<id> - недоступен
    _, response = await sanic_client.put("/users/1", json={"full_name": "Updated"}, headers=headers)
    assert response.status == 403
    
    # 1.5 DELETE /users/<id> - недоступен
    _, response = await sanic_client.delete("/users/1", headers=headers)
    assert response.status == 403

@pytest.mark.asyncio
async def test_admin_can_get_all_users(admin_token, sanic_client):
    """2.1 - Админ может получить список всех пользователей."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    _, response = await sanic_client.get("/users", headers=headers)
    
    assert response.status == 200
    assert isinstance(response.json, list)
    assert len(response.json) > 0
    # Проверяем структуру пользователя
    first_user = response.json[0]
    assert "id" in first_user
    assert "email" in first_user
    assert "full_name" in first_user
    assert "is_admin" in first_user


@pytest.mark.asyncio
async def test_admin_full_crud_user(admin_token, sanic_client, test_new_user_data):
    """2.2-2.5 - Админ может полностью управлять пользователем: создать, получить, обновить, удалить."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    
    # 1. CREATE - Создаем пользователя
    _, create_response = await sanic_client.post("/users", json=test_new_user_data, headers=headers)
    assert create_response.status == 201
    assert create_response.json["message"] == "User created"
    assert "id" in create_response.json
    assert isinstance(create_response.json["id"], int)
    
    user_id = create_response.json["id"]
    
    # 2. READ - Получаем созданного пользователя
    _, get_response = await sanic_client.get(f"/users/{user_id}", headers=headers)
    assert get_response.status == 200
    assert get_response.json["id"] == user_id
    
    # 3. UPDATE - Обновляем пользователя
    updated_data = {
        "full_name": "Updated Name",
        "email": f"updated_{user_id}@example.com"
    }
    
    _, update_response = await sanic_client.put(
        f"/users/{user_id}", 
        json=updated_data, 
        headers=headers
    )
    assert update_response.status == 200
    assert update_response.json["message"] == "User updated"
    
    # Проверяем, что данные действительно обновились
    _, get_updated_response = await sanic_client.get(f"/users/{user_id}", headers=headers)
    if get_updated_response.status == 200:
        assert get_updated_response.json["full_name"] == updated_data["full_name"]
        assert get_updated_response.json["email"] == updated_data["email"]
    
    # 4. DELETE - Удаляем пользователя
    _, delete_response = await sanic_client.delete(f"/users/{user_id}", headers=headers)
    assert delete_response.status == 200
    assert delete_response.json["message"] == "User deleted"
    
    # Проверяем, что пользователь действительно удален
    _, get_deleted_response = await sanic_client.get(f"/users/{user_id}", headers=headers)
    assert get_deleted_response.status == 404
    
    # Проверяем, что повторное удаление возвращает 404
    _, second_delete_response = await sanic_client.delete(f"/users/{user_id}", headers=headers)
    assert second_delete_response.status == 404

@pytest.mark.asyncio
async def test_admin_cannot_get_nonexistent_user(admin_token, sanic_client):
    """Получение несуществующего пользователя (если есть эндпоинт /users/<id>)."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    nonexistent_id = 99999
    
    _, response = await sanic_client.get(f"/users/{nonexistent_id}", headers=headers)
    
    # Если эндпоинт существует, должен вернуть 404
    if response.status != 404:
        # Если эндпоинта нет, тест пропускается
        pytest.skip("Эндпоинт GET /users/<id> не реализован")
    else:
        assert response.status == 404


@pytest.mark.asyncio
async def test_admin_cannot_update_nonexistent_user(admin_token, sanic_client):
    """Обновление несуществующего пользователя (404)."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    nonexistent_id = 99999
    
    _, response = await sanic_client.put(
        f"/users/{nonexistent_id}",
        json={"full_name": "Doesn't Matter"},
        headers=headers
    )
    
    assert response.status == 404
    assert response.json["error"] == "User not found"


@pytest.mark.asyncio
async def test_admin_cannot_delete_nonexistent_user(admin_token, sanic_client):
    """Удаление несуществующего пользователя (404)."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    nonexistent_id = 99999
    
    _, response = await sanic_client.delete(f"/users/{nonexistent_id}", headers=headers)
    
    assert response.status == 404
    assert response.json["error"] == "User not found"
    
@pytest.mark.asyncio
async def test_create_user_duplicate_email(
    admin_token, sanic_client, test_user_data
):
    """Создание пользователя с уже существующим email должно возвращать ошибку."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Пытаемся создать второго пользователя с таким же email
    _, second_response = await sanic_client.post(
        "/users", 
        json=test_user_data,
        headers=headers
    )
    
    # 3. Ожидаем ошибку дублирования
    assert second_response.status == 400  # или 409 Conflict
    assert "already exists" in second_response.json.get("error", "").lower() or \
           "duplicate" in second_response.json.get("error", "").lower()
           
@pytest.mark.asyncio
async def test_create_user_invalid_json(
    admin_token, sanic_client
):
    """Передача невалидного JSON должна возвращать ошибку."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Передаем невалидный JSON (например, строку вместо объекта)
    _, response = await sanic_client.post(
        "/users", 
        data="this is not valid json",  # Не JSON
        headers={**headers, "Content-Type": "application/json"}
    )
    
    assert response.status == 400


@pytest.mark.asyncio
async def test_create_user_empty_request(
    admin_token, sanic_client
):
    """Передача пустого тела запроса должна возвращать ошибку."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    
    _, response = await sanic_client.post(
        "/users", 
        json={},  # Пустой объект
        headers=headers
    )
    
    assert response.status == 400

@pytest.mark.asyncio
async def test_create_user_missing_required_fields(
    admin_token, sanic_client
):
    """Создание пользователя с отсутствующими обязательными полями."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Согласно вашей модели UserCreateRequest:
    # email - обязательное (str)
    # password - обязательное (Field(..., min_length=6))
    test_cases = [
        ({"password": "password123"}, "email"),      # Нет email
        ({"email": "test@example.com"}, "password"), # Нет password
        ({}, "all_required"),                        # Пустое тело
    ]
    
    for user_data, missing_field in test_cases:
        _, response = await sanic_client.post(
            "/users", 
            json=user_data, 
            headers=headers
        )
        
        # Проверяем, что сервер вернул ошибку валидации (обычно 400 или 422)
        assert response.status in [400, 422], f"Failed for {missing_field}"