import pytest
import hashlib
import os
import uuid
from decimal import Decimal

# Используем тот же ключ, что и в приложении
SECRET_KEY = os.getenv("BILLING_SECRET_KEY", "gfdmhghif38yrf9ew0jkf32")

def generate_signature(data: dict) -> str:
    # Сортируем ключи по алфавиту
    sorted_keys = sorted(data.keys())
    # Конкатенируем значения
    payload = "".join([str(data[key]) for key in sorted_keys])
    payload += SECRET_KEY
    return hashlib.sha256(payload.encode()).hexdigest()

@pytest.mark.asyncio
async def test_webhook_processing(sanic_client, admin_token):
    """Проверка успешной обработки (верная подпись) и начисления баланса."""
    
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    account_id = 1
    amount_to_add = Decimal("100.00")
    
    # 1. Данные для запроса
    payload = {
        "account_id": account_id,
        "amount": float(amount_to_add),
        "transaction_id": str(uuid.uuid4()),
        "user_id": 1
    }
    payload["signature"] = generate_signature(payload)

    # 2. Проверяем баланс ДО
    _, res_before = await sanic_client.get(f"/billing/accounts/{account_id}", headers=admin_headers)
    if res_before.status == 404:
        # Если счета нет, считаем начальный баланс нулевым
        balance_before = Decimal("0.00")
    else:
        # Если счет есть, берем его актуальный баланс
        assert res_before.status == 200
        balance_before = Decimal(str(res_before.json["balance"]))

    # 3. Отправляем вебхук
    _, response = await sanic_client.post("/billing/webhook", json=payload)
    assert response.status == 200

    # 4. Проверяем баланс ПОСЛЕ
    _, res_after = await sanic_client.get(f"/billing/accounts/{account_id}", headers=admin_headers)
    assert res_after.status == 200
    balance_after = Decimal(str(res_after.json["balance"]))
    
    # Проверка изменения баланса
    assert balance_after == balance_before + amount_to_add

@pytest.mark.asyncio
async def test_webhook_invalid_signature(sanic_client):
    """Проверка отклонения запроса с неверной подписью."""
    
    payload = {
        "account_id": 1,
        "amount": 100,
        "transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b",
        "user_id": 1,
        "signature": "a" * 64
    }

    _, response = await sanic_client.post("/billing/webhook", json=payload)
    
    # Ожидаем 403 Forbidden согласно логике проверки подписи
    assert response.status == 403
    
@pytest.mark.asyncio
async def test_webhook_idempotency(sanic_client, admin_token):
    """Проверка того, что повторная отправка транзакции не меняет баланс."""
    
    headers = {"Authorization": f"Bearer {admin_token}"}
    account_id = 1
    
    # 1. Готовим данные транзакции
    payload = {
        "account_id": account_id,
        "amount": 100,
        "transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b", # Фиксированный ID
        "user_id": 1
    }
    payload["signature"] = generate_signature(payload)

    # 2. Первый запрос (начисление)
    _, response1 = await sanic_client.post("/billing/webhook", json=payload)
    assert response1.status == 200

    # Запоминаем баланс после первого раза
    _, res_after_first = await sanic_client.get(f"/billing/accounts/{account_id}", headers=headers)
    balance_after_first = Decimal(str(res_after_first.json["balance"]))

    # 3. Второй запрос (с тем же transaction_id)
    _, response2 = await sanic_client.post("/billing/webhook", json=payload)
    assert response2.status == 200
    
    # 4. Проверяем, что баланс НЕ изменился
    _, res_after_second = await sanic_client.get(f"/billing/accounts/{account_id}", headers=headers)
    balance_after_second = Decimal(str(res_after_second.json["balance"]))
    
    assert balance_after_first == balance_after_second, "Баланс изменился при повторном вебхуке!"