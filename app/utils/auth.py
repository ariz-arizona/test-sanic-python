from functools import wraps
from sanic import exceptions, response
import jwt
import os

SECRET_KEY = os.getenv("SECRET_KEY", "super_secret_random_string_do_not_share")
ALGORITHM = os.getenv("ALGORITHM", "HS256")

def protected(f):
    @wraps(f)
    async def decorated_function(request, *args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            raise exceptions.Unauthorized("Missing or invalid token")
        
        token = auth_header.split(" ")[1]
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            request.ctx.user = payload
            request.ctx.user_id = payload.get("user_id")
            request.ctx.user_is_admin = payload.get("is_admin", False)
        except Exception:
            raise exceptions.Unauthorized("Invalid or expired token")
            
        return await f(request, *args, **kwargs)
    
    return decorated_function

def admin_required(f):
    @wraps(f)
    async def decorated_function(request, *args, **kwargs):
        user = getattr(request.ctx, "user", None)
        if not user or not user.get("is_admin"):
            raise exceptions.Forbidden("Доступ запрещен: требуются права администратора")
            
        return await f(request, *args, **kwargs)
    
    return decorated_function

def jwt_encode(payload):
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)