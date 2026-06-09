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