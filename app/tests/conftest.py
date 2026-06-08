import os
import asyncio
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sanic_testing import TestManager

from main import app
from models.user import Base

# Подключаем TestManager к приложению
TestManager(app)

# Настройка тестовой БД
DB_USER = os.getenv("POSTGRES_USER", "postgres")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "mysecretpassword")
DB_HOST = os.getenv("POSTGRES_HOST", "db-test")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "test")

TEST_DATABASE_URL = f"postgresql+asyncpg://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
test_engine = create_async_engine(TEST_DATABASE_URL, echo=True)

@pytest_asyncio.fixture
async def test_user_data():
    """Тестовые данные пользователя."""
    return {
        "username": os.getenv('USER_NAME'),
        "email": os.getenv('USER_EMAIL'),
        "password": os.getenv('USER_PASSWORD'),
    }
