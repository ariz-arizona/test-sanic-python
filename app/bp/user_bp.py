from sanic import Blueprint, Request, response
from sanic_ext import openapi
from sqlalchemy import update, delete, select

from models import User

from utils.auth import protected, admin_required
from utils.database import get_password_hash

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
    response={
        201: {"application/json": {"description": "User created", "type": "object"}},
    },
)
async def create_user(request: Request):
    data = request.json
    hashed_pw = get_password_hash(data["password"])
    new_user = User(
        email=data["email"],
        password=hashed_pw,
        full_name=data.get("full_name"),
        is_admin=data.get("is_admin", False),
    )
    request.ctx.session.add(new_user)
    await request.ctx.session.commit()
    return response.json({"message": "User created", "id": new_user.id}, status=201)


@user_bp.put("/users/<user_id:int>")
@openapi.definition(
    summary="Обновление данных пользователя",
    body={"application/json": UserUpdateRequest.model_json_schema()},
    response={
        200: {"application/json": {"description": "User updated", "type": "object"}},
        404: {"application/json": {"description": "User not found"}},
    },
)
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
    response={
        200: {"application/json": {"description": "User deleted", "type": "object"}},
        404: {"application/json": {"description": "User not found"}},
    },
)
async def delete_user(request: Request, user_id: int):
    stmt = delete(User).where(User.id == user_id)
    result = await request.ctx.session.execute(stmt)
    await request.ctx.session.commit()

    if result.rowcount == 0:
        return response.json({"error": "User not found"}, status=404)
    return response.json({"message": "User deleted"})
