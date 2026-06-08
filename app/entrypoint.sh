#!/bin/sh
set -e

if [ -f .env ]; then
    echo "Loading .env file..."
    export $(grep -v '^#' .env | xargs)
fi

echo "Running migrations..."
alembic upgrade head

echo "Starting application..."
exec "$@"