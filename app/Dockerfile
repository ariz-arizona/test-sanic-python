# Используем стабильный Python 3.12
FROM python:3.12-slim

# Отключаем буферизацию логов и создание .pyc файлов
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/root/.local/bin:$PATH"

# Устанавливаем системные зависимости
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    gcc \
    build-essential \
    libpq-dev \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# Устанавливаем Poetry
RUN curl -sSL https://install.python-poetry.org | python3 -

# Устанавливаем рабочую директорию
WORKDIR /app

# Копируем конфигурацию зависимостей (для кэширования слоев Docker)
COPY pyproject.toml poetry.lock* /app/

# Устанавливаем зависимости (без создания virtualenv)
RUN poetry config virtualenvs.create false \
    && poetry install --no-root --no-interaction --no-ansi

# Копируем остальной код проекта
COPY . /app/

# В продакшене лучше использовать --workers для многопоточности
CMD ["sanic", "main:app", "--host", "0.0.0.0", "--port", "8000"]