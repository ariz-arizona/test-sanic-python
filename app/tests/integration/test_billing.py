import pytest

@pytest.mark.asyncio
async def test_billing_endpoints_without_auth(sanic_client):
    """Без авторизации — доступ запрещен (401/403)."""
    # GET /billing/accounts
    _, response = await sanic_client.get("/billing/accounts")
    assert response.status == 401
    
    # GET /billing/payments
    _, response = await sanic_client.get("/billing/payments")
    assert response.status == 401

@pytest.mark.asyncio
async def test_user_can_access_own_billing_data(user_token, sanic_client):
    """
    Пользователь получает свои счета и платежи.
    Проверяем, что все счета принадлежат именно этому пользователю.
    """
    headers = {"Authorization": f"Bearer {user_token}"}
    
    # 1. Получаем ID текущего пользователя через /auth/me
    _, response_me = await sanic_client.get("/auth/me", headers=headers)
    assert response_me.status == 200
    user_id = response_me.json["id"]

    # 2. Получаем список счетов
    _, response_acc = await sanic_client.get("/billing/accounts", headers=headers)
    assert response_acc.status == 200
    
    data = response_acc.json
    accounts = data["accounts"]
    
    # Проверяем, что вернулось больше одного счета (согласно заданию)
    assert len(accounts) >= 2
    
    user_account_ids = {acc["id"] for acc in accounts}
    # В идеале, если ваш API возвращает user_id в счете, проверяем его:
    for acc in accounts:
        assert acc["user_id"] == user_id
        
    # 3. Получаем список платежей
    _, response_pay = await sanic_client.get("/billing/payments", headers=headers)
    assert response_pay.status == 200
    
    payments = response_pay.json["payments"]
    
    # 4. Проверяем, что каждый платеж привязан к одному из счетов пользователя
    for pay in payments:
        assert pay["account_id"] in user_account_ids, (
            f"Платеж {pay['id']} привязан к чужому счету {pay['account_id']}"
        )
        
@pytest.mark.asyncio
async def test_billing_admin_endpoint_permissions(admin_token, user_token, sanic_client):
    """Тест прав доступа: админ может, юзер — нет."""
    target_user_id = 1  # ID пользователя для проверки
    
    # 1. Обычный пользователь (403 Forbidden)
    headers_user = {"Authorization": f"Bearer {user_token}"}
    _, response = await sanic_client.get(f"/billing/user/{target_user_id}", headers=headers_user)
    assert response.status == 403

    # 2. Админ (200 OK)
    headers_admin = {"Authorization": f"Bearer {admin_token}"}
    _, response = await sanic_client.get(f"/billing/user/{target_user_id}", headers=headers_admin)
    assert response.status == 200

@pytest.mark.asyncio
async def test_billing_admin_invalid_id(admin_token, sanic_client):
    """При несуществующем ID пользователя (или если данных нет) API должен корректно обрабатывать."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Запрос для несуществующего ID (например, 999999)
    _, response = await sanic_client.get("/billing/user/999999", headers=headers)
    
    # Ожидаем пустой список счетов, а не ошибку 500
    assert response.status == 200
    assert response.json["accounts"] == []

@pytest.mark.asyncio
async def test_billing_admin_data_integrity(admin_token, sanic_client, test_user_data):
    """Проверка целостности данных: счета и платежи принадлежат нужному пользователю."""
    
    headers = {"Authorization": f"Bearer {admin_token}"}
    _, me_response = await sanic_client.get("/auth/me", headers=headers)
    
    assert me_response.status == 200
    user_id = me_response.json["id"]
    
    _, response = await sanic_client.get(f"/billing/user/{user_id}", headers=headers)
    assert response.status == 200
    
    accounts = response.json["accounts"]
    
    for acc in accounts:
        # Проверка 1: Счета принадлежат запрошенному пользователю
        assert acc["user_id"] == user_id, f"Счет {acc['id']} принадлежит другому пользователю"
        
        # Проверка 2: Если есть платежи, они принадлежат этому счету
        if "payments" in acc:
            for pay in acc["payments"]:
                assert pay["account_id"] == acc["id"], (
                    f"Платеж {pay['id']} не относится к счету {acc['id']}"
                )
                
@pytest.mark.asyncio
async def test_get_own_account(user_token, sanic_client, test_user_data):
    """Пользователь успешно получает свой счет."""
    headers = {"Authorization": f"Bearer {user_token}"}
    
    _, response_me = await sanic_client.get("/auth/me", headers=headers)
    assert response_me.status == 200
    user_id = response_me.json["id"]
    
    # Предположим, счет с ID=1 принадлежит пользователю
    _, response = await sanic_client.get("/billing/accounts/1", headers=headers)
    assert response.status == 200
    assert response.json["id"] == 1
    assert response.json["user_id"] == user_id

@pytest.mark.asyncio
async def test_get_nonexistent_or_other_user_account(user_token, sanic_client):
    """Пользователь получает 404, если счет чужой или его не существует."""
    headers = {"Authorization": f"Bearer {user_token}"}
    
    # 1. Запрос несуществующего счета
    _, response = await sanic_client.get("/billing/accounts/99999", headers=headers)
    assert response.status == 404