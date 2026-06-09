import os
from sanic import Blueprint, Request, response
from sanic_ext import openapi, validate
from sqlalchemy import select
from models import Account, Payment  # Импортируйте ваши модели
from utils.auth import protected  # Ваш декоратор для проверки JWT
from schemas import AccountsResponse, PaymentsResponse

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