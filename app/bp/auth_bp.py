import datetime
import jwt
import os
from sanic import Blueprint, Request, response
from sanic.exceptions import Unauthorized
from sanic_ext import openapi, validate
from sqlalchemy import select

from models import User
from database import verify_password
from schemas import LoginRequest, TokenResponse, UserMeResponse
from auth import protected

SECRET_KEY = os.getenv("SECRET_KEY", "super_secret_random_string_do_not_share")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

auth_bp = Blueprint("auth", url_prefix="/auth")


@auth_bp.post("/login")
@openapi.definition(
    summary="Авторизация пользователя",
    description="Принимает email и пароль, возвращает JWT токен",
    body={"application/json": LoginRequest.model_json_schema()},
    response={
        200: {"application/json": TokenResponse.model_json_schema()},
        401: {"application/json": {"description": "Invalid email or password"}},
    },
)
@validate(json=LoginRequest)
async def login(request: Request, body: LoginRequest):
    email = body.email
    password = body.password

    result = await request.ctx.session.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    # Проверка (всегда используем одно и то же сообщение для безопасности)
    if not user or not verify_password(password, user.password):
        raise Unauthorized("Invalid email or password")

    # Генерируем токен
    payload = {
        "user_id": user.id,
        "email": user.email,
        "is_admin": user.is_admin,
        "exp": datetime.datetime.now(datetime.timezone.utc)
        + datetime.timedelta(hours=24),
    }

    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    token_data = TokenResponse(token=token)
    return response.json(token_data.model_dump())


@auth_bp.get("/me")
@openapi.definition(
    summary="Получение профиля текущего пользователя",
    secured={"token": []},
    description="Возвращает данные авторизованного пользователя на основе JWT-токена",
    response={
        200: {"application/json": UserMeResponse.model_json_schema()},
        401: {"application/json": {"description": "Unauthorized"}},
        404: {"application/json": {"description": "User not found"}},
    },
)
@protected
async def get_me(request: Request):
    # Получаем ID из токена, который записал декоратор @protected
    user_id = request.ctx.user.get("user_id")

    # Используем сессию, созданную в middleware
    session = request.ctx.session

    # Выполняем запрос
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        return response.json({"error": "User not found"}, status=404)

    # Возвращаем данные
    return response.json(
        {"id": user.id, "email": user.email, "full_name": user.full_name}
    )