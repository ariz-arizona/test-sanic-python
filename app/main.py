import os
import logging
from sanic import Sanic, Request, response
from sanic.exceptions import Unauthorized, BadRequest, Forbidden, NotFound
from sanic_ext import Extend
from sanic_ext.exceptions import ValidationError
from sanic_ext.extensions.openapi.definitions import Server

from utils.database import get_session_factory, engine
from bp import auth_bp, user_bp, billing_bp
from logger import logger

NGINX_PORT = os.getenv("NGINX_PORT", "81")

app = Sanic("MySanicApp")
AsyncSessionLocal = get_session_factory(engine)
app.config.SESSION_FACTORY = AsyncSessionLocal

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
    if app.config.get("TESTING", False):
        return
    app.ext.openapi._servers.append(Server(f"http://localhost:{NGINX_PORT}"))


@app.middleware("request")
async def inject_session(request):
    # В обычном режиме создаем новую сессию
    factory = app.config.SESSION_FACTORY
    request.ctx.session = factory()


@app.middleware("response")
async def close_session(request, response):
    # Закрываем сессию после ответа
    if hasattr(request.ctx, "session"):
        await request.ctx.session.close()


@app.exception(NotFound)
async def handle_notfound(request, exception):
    logger.warning(
        f"NotFound: {exception.message} | Path: {request.path} | IP: {request.ip}"
    )
    return response.json(
        {"description": f"{exception.status_code} NotFound: {exception.message}"},
        status=exception.status_code,
    )


@app.exception(Forbidden)
async def handle_badrequest(request, exception):
    logger.warning(
        f"Forbidden: {exception.message} | Path: {request.path} | IP: {request.ip}"
    )
    return response.json(
        {"description": f"{exception.status_code} Forbidden: {exception.message}"},
        status=exception.status_code,
    )


@app.exception(BadRequest)
async def handle_badrequest(request, exception):
    logger.warning(
        f"Bad Request: {exception.message} | Path: {request.path} | IP: {request.ip}"
    )
    return response.json(
        {"description": f"{exception.status_code} Bad Request: {exception.message}"},
        status=exception.status_code,
    )


@app.exception(Unauthorized)
async def handle_unauthorized(request, exception):
    logger.warning(
        f"Unauthorized: {exception.message} | Path: {request.path} | IP: {request.ip}"
    )
    return response.json(
        {"description": f"{exception.status_code} Unauthorized: {exception.message}"},
        status=exception.status_code,
    )


@app.exception(ValidationError)
async def handle_validation_error(request, exception):
    logger.error(f"Validation error: {exception} | Path: {request.path}")
    return response.json(
        {
            "description": f"{exception.status_code} Validation failed {exception.message}",
        },
        status=exception.status_code,
    )


@app.exception(Exception)
async def handle_general_exception(request, exception):
    logger.critical(
        f"Unhandled: {type(exception).__name__}: {str(exception)} | Path: {request.path}",
        exc_info=True,
    )
    return response.json({"description": "500 Internal Server Error"}, status=500)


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
app.blueprint(billing_bp)

if __name__ == "__main__":
    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", 8000))
    app.run(host=host, port=port)
