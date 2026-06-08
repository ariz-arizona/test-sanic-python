import os
from sanic import Sanic, response

app = Sanic("MySanicApp")

# Читаем параметры из переменных окружения с дефолтными значениями
DB_USER = os.getenv("POSTGRES_USER", "postgres")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "mysecretpassword")
DB_HOST = os.getenv("POSTGRES_HOST", "db")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "main")  # Дефолтное имя базы 'main'

# Собираем строку подключения
DATABASE_URL = f"postgresql+asyncpg://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

@app.get("/")
async def handle_root(request):
    return response.json({
        "message": "Hello from Sanic!",
        "db_name": DB_NAME,
        "status": "connected"
    })

if __name__ == "__main__":
    host = os.getenv("APP_HOST", "0.0.0.0")
    port = int(os.getenv("APP_PORT", 8000))
    app.run(host=host, port=port)