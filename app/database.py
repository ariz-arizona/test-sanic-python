# app/database.py
import os
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from passlib.context import CryptContext
from .models import Base, User

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    users_to_create = [
        {
            "email": os.getenv("ADMIN_EMAIL", "admin@admin.com"),
            "pass": os.getenv("ADMIN_PASSWORD", "secretpassword"),
            "name": os.getenv("ADMIN_NAME", "Admin Admin"),
            "is_admin": True
        },
        {
            "email": os.getenv("USER_EMAIL", "test@example.com"),
            "pass": os.getenv("USER_PASSWORD", "password123"),
            "name": os.getenv("USER_FULL_NAME", "Test User"),
            "is_admin": False
        }
    ]
    
    async with AsyncSessionLocal() as session:
        for user_data in users_to_create:
            result = await session.execute(select(User).filter_by(email=user_data["email"]))
            
            if not result.scalar():
                new_user = User(
                    email=user_data["email"],
                    password=pwd_context.hash(user_data["pass"]),
                    full_name=user_data["name"],
                    is_admin=user_data["is_admin"]
                )
                session.add(new_user)
                # Делаем commit внутри цикла, чтобы каждый пользователь создавался отдельно
                await session.commit()
                print(f"Пользователь {user_data['email']} (admin={user_data['is_admin']}) создан.")