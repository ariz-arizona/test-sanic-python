import os
import logging
import asyncio
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import sessionmaker
from sanic_testing import TestManager

from main import app
from utils.database import get_session_factory
from models.user import Base

# Подключаем TestManager к приложению
TestManager(app)

# Настройка тестовой БД
DB_USER = os.getenv("POSTGRES_USER", "postgres")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "mysecretpassword")
DB_HOST = os.getenv("POSTGRES_HOST", "db-test")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "test")

DATABASE_URL = f"postgresql+asyncpg://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

@pytest_asyncio.fixture(scope="session")
def event_loop():
    """Создаем один цикл на весь сеанс тестов"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()
    
@pytest_asyncio.fixture(scope="function")
async def db_engine(event_loop):
    """Теперь движок гарантированно привязан к текущему event_loop"""
    engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        poolclass=NullPool
    )
    # Создаем таблицы здесь, если нужно
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    yield engine
    
    await engine.dispose()
    
@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_test_db(db_engine):
    """
    Эта фикстура берет движок, создает фабрику и 
    внедряет её в приложение на время теста.
    """
    # 1. Создаем тестовую фабрику
    test_factory = get_session_factory(db_engine)
    
    # 2. Сохраняем оригинал для отката
    original_factory = app.config.SESSION_FACTORY
    
    # 3. Подменяем
    app.config.SESSION_FACTORY = test_factory
    
    yield  # Здесь выполняется сам тест
    
    # 4. Откатываем назад (важно!)
    app.config.SESSION_FACTORY = original_factory

@pytest_asyncio.fixture(scope="function")
async def sanic_client():
    # TestManager уже привязан к app, просто отдаем asgi_client
    # Не нужно создавать клиент заново и закрывать его вручную
    yield app.asgi_client
    

# Отключаем все ненужные логгеры
@pytest.fixture(scope="session", autouse=True)
def disable_noisy_loggers():
    # Отключаем SQLAlchemy логи
    logging.getLogger("sqlalchemy").setLevel(logging.CRITICAL)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.CRITICAL)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.CRITICAL)
    logging.getLogger("sqlalchemy.dialects").setLevel(logging.CRITICAL)

    # Отключаем asyncpg логи
    logging.getLogger("asyncpg").setLevel(logging.CRITICAL)

    # Отключаем Sanic логи
    logging.getLogger("sanic").setLevel(logging.CRITICAL)
    logging.getLogger("sanic.error").setLevel(logging.CRITICAL)
    logging.getLogger("sanic.root").setLevel(logging.CRITICAL)

    # Отключаем urllib3
    logging.getLogger("urllib3").setLevel(logging.CRITICAL)

    # Оставляем только CRITICAL для всех остальных
    logging.getLogger().setLevel(logging.CRITICAL)


# Перехватываем и сокращаем трейсбеки
@pytest.hookimpl(tryfirst=True)
def pytest_exception_interact(node, call, report):
    """Сокращаем длинные трейсбеки"""
    if hasattr(report, "longrepr"):
        # Заменяем длинный трейсбек на короткий
        lines = str(report.longrepr).split("\n")
        if len(lines) > 20:  # Если больше 20 строк, обрезаем
            short_traceback = []
            for line in lines[:10]:  # Первые 10 строк
                short_traceback.append(line)
            short_traceback.append(
                "... (traceback truncated, see log file for details)"
            )
            for line in lines[-5:]:  # Последние 5 строк
                short_traceback.append(line)
            report.longrepr = "\n".join(short_traceback)



@pytest_asyncio.fixture
async def test_user_data():
    """Тестовые данные обычного пользователя."""
    return {
        "username": os.getenv("USER_NAME"),
        "email": os.getenv("USER_EMAIL"),
        "password": os.getenv("USER_PASSWORD"),
    }


@pytest_asyncio.fixture
async def test_admin_data():
    """Тестовые данные администратора."""
    return {
        "username": os.getenv("ADMIN_NAME"),
        "email": os.getenv("ADMIN_EMAIL"),
        "password": os.getenv("ADMIN_PASSWORD"),
    }


@pytest_asyncio.fixture
async def user_token(test_user_data, sanic_client):
    """Фикстура для получения токена обычного пользователя."""
    login_data = {
        "email": test_user_data["email"],
        "password": test_user_data["password"]
    }
    _, response = await sanic_client.post("/auth/login", json=login_data)
    assert response.status == 200
    assert "token" in response.json
    return response.json["token"]


@pytest_asyncio.fixture
async def admin_token(test_admin_data, sanic_client):
    """Фикстура для получения токена администратора."""
    login_data = {
        "email": test_admin_data["email"],
        "password": test_admin_data["password"]
    }
    _, response = await sanic_client.post("/auth/login", json=login_data)
    assert response.status == 200
    assert "token" in response.json
    return response.json["token"]

@pytest_asyncio.fixture
async def test_new_user_data():
    """Данные для создания нового пользователя (уникальные)."""
    import time
    timestamp = int(time.time())
    return {
        "email": f"test_{timestamp}@example.com",
        "password": "newpassword123",
        "full_name": "New Test User",
        "is_admin": False
    }


@pytest_asyncio.fixture
async def created_user_id(test_new_user_data, admin_token, sanic_client):
    """Создает пользователя через API и возвращает его ID."""
    headers = {"Authorization": f"Bearer {admin_token}"}
    _, response = await sanic_client.post("/users", json=test_new_user_data, headers=headers)
    assert response.status == 201
    assert "id" in response.json
    return response.json["id"]
