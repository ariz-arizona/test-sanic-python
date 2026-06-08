# auth.py
import os

from functools import wraps
from sanic import exceptions
import jwt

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
        except Exception:
            raise exceptions.Unauthorized("Invalid or expired token")
            
        return await f(request, *args, **kwargs)
    return decorated_function