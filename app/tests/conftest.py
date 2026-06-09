import os
import logging
import pytest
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
    if hasattr(report, 'longrepr'):
        # Заменяем длинный трейсбек на короткий
        lines = str(report.longrepr).split('\n')
        if len(lines) > 20:  # Если больше 20 строк, обрезаем
            short_traceback = []
            for line in lines[:10]:  # Первые 10 строк
                short_traceback.append(line)
            short_traceback.append("... (traceback truncated, see log file for details)")
            for line in lines[-5:]:  # Последние 5 строк
                short_traceback.append(line)
            report.longrepr = '\n'.join(short_traceback)

@pytest_asyncio.fixture
async def test_user_data():
    """Тестовые данные пользователя."""
    return {
        "username": os.getenv('USER_NAME'),
        "email": os.getenv('USER_EMAIL'),
        "password": os.getenv('USER_PASSWORD'),
    }
