import logging
from sanic import Blueprint, Request, response
from sanic_ext import openapi, validate
from sqlalchemy import update, delete, select

from models import User

from utils.auth import protected, admin_required
from utils.database import get_password_hash
from logger import logger

# Предполагается, что вы создали эти схемы в schemas.py
from schemas import UserResponse, UserCreateRequest, UserUpdateRequest

user_bp = Blueprint("user_routes")


@user_bp.get("/users")
@openapi.definition(
    summary="Получение списка всех пользователей",
    description="Доступно только администраторам.",
    secured={"token": []},
    response={
        200: {
            "application/json": {
                "type": "array",
                "items": UserResponse.model_json_schema(),
            }
        },
    },
)
@protected
@admin_required
async def get_all_users(request: Request):
    result = await request.ctx.session.execute(select(User))
    users = result.scalars().all()
    return response.json([UserResponse.model_validate(u).model_dump() for u in users])


@user_bp.post("/users")
@openapi.definition(
    summary="Создание нового пользователя",
    body={"application/json": UserCreateRequest.model_json_schema()},
    secured={"token": []},
    response={
        201: {"application/json": {"description": "User created", "type": "object"}},
    },
)
@protected
@admin_required
@validate(json=UserCreateRequest)
async def create_user(request: Request, body: UserCreateRequest):
    email = body.email
    password = body.password
    full_name = body.full_name
    is_admin = body.is_admin
    
    if not full_name:
        full_name = email
    
    stmt = select(User).where(User.email == email)
    result = await request.ctx.session.execute(stmt)
    existing_user = result.scalar_one_or_none()
    
    logger.info(existing_user)
    
    if existing_user:
        return response.json(
            {"error": f"User with email {email} already exists"}, 
            status=400
        )
        
    hashed_pw = get_password_hash(password)
    new_user = User(
        email=email,
        password=hashed_pw,
        full_name=full_name,
        is_admin=is_admin,
    )
    request.ctx.session.add(new_user)
    await request.ctx.session.commit()
    return response.json({"message": "User created", "id": new_user.id}, status=201)


@user_bp.get("/users/<user_id:int>")
@openapi.definition(
    summary="Получение пользователя по ID",
    secured={"token": []},
    response={
        200: {
            "application/json": {
                "description": "User found",
                "schema": UserResponse.model_json_schema(),
            }
        },
        404: {"application/json": {"description": "User not found"}},
    },
)
@protected
@admin_required
async def get_user(request: Request, user_id: int):
    """Получить информацию о пользователе по его ID"""

    # Запрос к базе данных для получения пользователя
    stmt = select(User).where(User.id == user_id)
    result = await request.ctx.session.execute(stmt)
    user = result.scalar_one_or_none()

    if not user:
        return response.json({"error": "User not found"}, status=404)

    # Преобразуем ORM объект в Pydantic модель и возвращаем JSON
    user_response = UserResponse.model_validate(user)
    return response.json(user_response.model_dump(), status=200)


@user_bp.put("/users/<user_id:int>")
@openapi.definition(
    summary="Обновление данных пользователя",
    body={"application/json": UserUpdateRequest.model_json_schema()},
    secured={"token": []},
    response={
        200: {"application/json": {"description": "User updated", "type": "object"}},
        404: {"application/json": {"description": "User not found"}},
    },
)
@protected
@admin_required
async def update_user(request: Request, user_id: int):
    data = request.json
    stmt = update(User).where(User.id == user_id).values(**data)
    result = await request.ctx.session.execute(stmt)
    await request.ctx.session.commit()

    if result.rowcount == 0:
        return response.json({"error": "User not found"}, status=404)
    return response.json({"message": "User updated"})


@user_bp.delete("/users/<user_id:int>")
@openapi.definition(
    summary="Удаление пользователя",
    secured={"token": []},
    response={
        200: {"application/json": {"description": "User deleted", "type": "object"}},
        404: {"application/json": {"description": "User not found"}},
    },
)
@protected
@admin_required
async def delete_user(request: Request, user_id: int):
    stmt = delete(User).where(User.id == user_id)
    result = await request.ctx.session.execute(stmt)
    await request.ctx.session.commit()

    if result.rowcount == 0:
        return response.json({"error": "User not found"}, status=404)
    return response.json({"message": "User deleted"})
