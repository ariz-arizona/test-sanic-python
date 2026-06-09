import os
from sanic import Blueprint, Request, response
from sanic.exceptions import NotFound, Forbidden
from sanic_ext import openapi, validate
from sqlalchemy import select, exists
from sqlalchemy.orm import selectinload
from models import Account, Payment 
from utils.auth import protected, admin_required
from utils.billing import verify_webhook_signature
from schemas import AccountsResponse, PaymentsResponse, AccountDetailSchema, WebhookRequest, AccountSchema

billing_bp = Blueprint("billing", url_prefix="/billing")

@billing_bp.get("/accounts")
@openapi.definition(
    summary="Получение счетов пользователя",
    description="Возвращает список всех счетов текущего пользователя и его баланс",
    secured={"token": []},
    response={
        200: {"application/json": AccountsResponse.model_json_schema()}
    },
)
@protected
async def get_accounts(request: Request):
    user_id = request.ctx.user.get("user_id")
    session = request.ctx.session

    stmt = select(Account).where(Account.user_id == user_id)
    result = await session.execute(stmt)
    accounts = result.scalars().all()

    # Формируем ответ через Pydantic
    data = AccountsResponse(
        total_accounts=len(accounts),
        accounts=accounts
    )
    
    return response.json(data.model_dump(mode='json'))

@billing_bp.get("/accounts/<account_id:int>") # Теперь ожидаем строку (external_id)
@protected
@openapi.definition(
    summary="Получение аккаунта по внешнему ID",
    description="Пользователь видит свой аккаунт по его внешнему ID, админ видит любой",
    secured={"token": []},
    response={
        200: {"application/json": AccountDetailSchema.model_json_schema()},
        404: {"description": "Account not found"}
    },
)
async def get_account_by_id(request: Request, account_id: int):
    user_id = request.ctx.user_id
    is_admin = request.ctx.user_is_admin
    session = request.ctx.session

    # Ищем счет по external_id
    stmt = (
        select(Account)
        .options(selectinload(Account.payments))
        .where(Account.external_id == account_id)
    )

    # Если пользователь не админ, ограничиваем выборку его владельцем
    if not is_admin:
        stmt = stmt.where(Account.user_id == user_id)

    result = await session.execute(stmt)
    account = result.scalar_one_or_none()

    if not account:
        raise NotFound("Account not found")

    data = AccountDetailSchema.model_validate(account).model_dump(mode='json')
    
    return response.json(data)

@billing_bp.get("/payments")
@openapi.definition(
    summary="Получение истории платежей",
    description="Возвращает список всех пополнений счета пользователя",
    secured={"token": []},
    response={
        200: {"application/json": PaymentsResponse.model_json_schema()}
    },
)
@protected
async def get_payments(request: Request):
    user_id = request.ctx.user.get("user_id")
    session = request.ctx.session

    stmt = select(Payment).join(Account).where(Account.user_id == user_id)
    result = await session.execute(stmt)
    payments = result.scalars().all()

    # Формируем ответ через Pydantic
    data = PaymentsResponse(payments=payments)
    
    return response.json(data.model_dump(mode='json'))

@billing_bp.get("/user/<user_id:int>")
@protected
@admin_required
@openapi.definition(
    summary="Получение счетов пользователя (только для админов)",
    description="Админ может получить список счетов любого пользователя по его ID",
    secured={"token": []},
    response={
        200: {"application/json": AccountsResponse.model_json_schema()},
        403: {"description": "Access denied: Admins only"},
    },
)
async def get_user_accounts_by_admin(request: Request, user_id: int):
    session = request.ctx.session

    stmt = (
        select(Account)
        .options(selectinload(Account.payments))
        .where(Account.user_id == user_id)
    )
    result = await session.execute(stmt)
    accounts = result.scalars().all()

    # Используем AccountAdminSchema с платежами
    data = [AccountDetailSchema.model_validate(acc).model_dump(mode='json') for acc in accounts]
    
    return response.json({"accounts": data})

@billing_bp.post("/webhook")
@validate(json=WebhookRequest)
async def handle_webhook(request: Request, body: WebhookRequest):
    data_dict = body.model_dump()
    signature = data_dict.pop("signature")
    
    if not verify_webhook_signature(data_dict, signature):
        raise Forbidden("Invalid signature")
        
    session = request.ctx.session
    
    async with session.begin():
        # 1. Проверяем идемпотентность (платеж уже был)
        transaction_exists = await session.scalar(
            select(exists().where(Payment.external_id == body.transaction_id))
        )
        if transaction_exists:
            return response.json({"status": "ok", "message": "Transaction already processed"})
        
        # 2. Ищем счет по внешнему идентификатору (body.account_id -> это external_id)
        # Убедимся, что счет принадлежит именно этому пользователю
        stmt = select(Account).where(
            Account.external_id == int(body.account_id),
            Account.user_id == body.user_id
        )
        result = await session.execute(stmt)
        account = result.scalar_one_or_none()
        
        # 3. Если счета нет — создаем новый с этим внешним ID
        if not account:
            account = Account(
                external_id=body.account_id,
                user_id=body.user_id,
                balance=0
            )
            session.add(account)
            await session.flush()
        
        # 4. Начисляем сумму
        account.balance += body.amount
        
        # 5. Сохраняем платеж
        payment = Payment(
            account_id=account.id,
            external_id=str(body.transaction_id),
            amount=body.amount
        )
        session.add(payment)
        
    return response.json({"status": "ok"})