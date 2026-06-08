import os
from sanic import Sanic, Request, response
from sanic.exceptions import Unauthorized
from sanic_ext import Extend
from sanic_ext.extensions.openapi.definitions import Server

from database import AsyncSessionLocal
from bp import auth_bp, user_bp

SECRET_KEY = os.getenv("SECRET_KEY", "super_secret_random_string_do_not_share")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
NGINX_PORT = os.getenv("NGINX_PORT", "81")

app = Sanic("MySanicApp")
Extend(
    app,
    config={
        "oas_ui_swagger": True,
        "oas_url_prefix": "/docs",
        "swagger_ui_configuration": {
            "tryItOutEnabled": True,
            "docExpansion": "list",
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


# Регистрируем блюпринты
app.blueprint(auth_bp) 
app.blueprint(user_bp)

if __name__ == "__main__":
    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", 8000))
    app.run(host=host, port=port)