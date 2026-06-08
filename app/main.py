import os
import datetime
from sanic import Sanic, response, exceptions
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select
import jwt

from models import User
from database import verify_password, engine, AsyncSessionLocal

app = Sanic("MySanicApp")

SECRET_KEY = os.getenv("SECRET_KEY", "super_secret_random_string_do_not_share")
ALGORITHM = os.getenv("ALGORITHM", "HS256") 

@app.middleware("request")
async def inject_session(request):
    # Создаем НОВУЮ сессию для этого конкретного запроса
    request.ctx.session = AsyncSessionLocal()

@app.middleware("response")
async def close_session(request, response):
    # Закрываем сессию после ответа
    if hasattr(request.ctx, "session"):
        await request.ctx.session.close()

@app.get("/")
async def handle_root(request):
    return response.json({
        "message": "Hello from Sanic!",
    })
    
async def get_user_by_email(email: str):
    # Используем фабрику для создания сессии
    async with AsyncSessionLocal() as session:
        # Формируем запрос
        stmt = select(User).where(User.email == email)
        result = await session.execute(stmt)
        
        # Получаем результат
        user = result.scalar_one_or_none()
        return user
    
@app.post("/login")
async def login(request):
    data = request.json
    
    if not data or "email" not in data or "password" not in data:
        raise exceptions.BadRequest("Missing email or password")

    email = data.get("email")
    password = data.get("password")
    
    # Получаем пользователя из БД
    result = await request.ctx.session.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    
    # Проверка (всегда используем одно и то же сообщение для безопасности)
    if not user or not verify_password(password, user.password):
        raise exceptions.Unauthorized("Invalid email or password")

    # Генерируем токен
    payload = {
        "user_id": user.id,
        "email": user.email,
        "is_admin": user.is_admin,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=24)
    }
    
    token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    return response.json({"token": token})

if __name__ == "__main__":
    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", 8000))
    app.run(host=host, port=port)