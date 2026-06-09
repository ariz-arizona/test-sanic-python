import os
from sanic import Blueprint, Request, response
from sanic_ext import openapi, validate
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from models import Account, Payment 
from utils.auth import protected, admin_required
from schemas import AccountsResponse, PaymentsResponse, AccountAdminSchema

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
    data = [AccountAdminSchema.model_validate(acc).model_dump(mode='json') for acc in accounts]
    
    return response.json({"accounts": data})