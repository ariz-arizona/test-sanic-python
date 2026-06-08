import os
import datetime
import jwt
from sanic import Sanic, Request, response
from sanic.exceptions import Unauthorized
from sanic_ext import Extend, openapi, validate
from sanic_ext.extensions.openapi.definitions import Server
from sqlalchemy import select

from models import User
from database import verify_password, AsyncSessionLocal
from schemas import (
    LoginRequest,
    TokenResponse,
    UserMeResponse,
)
from auth import protected
from crud_users import user_bp

SECRET_KEY = os.getenv("SECRET_KEY", "super_secret_random_string_do_not_share")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
NGINX_PORT = os.getenv("NGINX_PORT", "81")

app = Sanic("MySanicApp")
Extend(
    app,
    config={
        "oas_ui_swagger": True,
        "oas_url_prefix": "/docs",
        "oas_ui_config": {
            "tryItOutEnabled": True,
            "supportedSubmitMethods": ["get", "post", "put", "delete", "patch"],
            "defaultModelExpandDepth": 0,
        },
        "oas_autospec": True,
    },
)
app.ext.openapi.add_security_scheme(
    "token", "http", scheme="bearer", bearer_format="JWT"
)


@app.before_server_start
async def setup_openapi(app):
    app.ext.openapi._servers.append(Server(f"http://localhost:{NGINX_PORT}"))


@app.middleware("request")
async def inject_session(request):
    # Создаем НОВУЮ сессию для этого конкретного запроса
    request.ctx.session = AsyncSessionLocal()


@app.middleware("response")
async def close_session(request, response):
    # Закрываем сессию после ответа
    if hasattr(request.ctx, "session"):
        await request.ctx.session.close()

@app.exception(Unauthorized)
async def handle_unauthorized(request, exception):
    return response.json(
        {"description": f"{exception.status_code} Unauthorized: {exception.message}"}, 
        status=401
    )
    
@app.get("/")
async def handle_root(request):
    return response.json(
        {
            "message": "Hello from Sanic!",
        }
    )


app.blueprint(user_bp)


@app.post("/login")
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


@app.get("/me")
@openapi.definition(
    summary="Получение профиля текущего пользователя",
    secured={"token": []},
    description="Возвращает данные авторизованного пользователя на основе JWT-токена",
    # Описываем, что ожидает получить клиент при успехе (код 200)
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


if __name__ == "__main__":
    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", 8000))
    app.run(host=host, port=port)
