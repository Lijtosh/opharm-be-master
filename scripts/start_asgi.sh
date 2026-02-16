#!/bin/bash

# Set default values for database and Redis if not provided
DB_HOST=${DB_HOST:-db}
DB_PORT=${DB_PORT:-5432}
REDIS_HOST=${REDIS_HOST:-redis}
REDIS_PORT=${REDIS_PORT:-6379}
REDIS_PASSWORD=${REDIS_PASSWORD:-}

echo "Waiting for database to be ready at ${DB_HOST}:${DB_PORT}..."
while ! nc -z ${DB_HOST} ${DB_PORT}; do sleep 1; done
echo "Database is ready!"
echo "Waiting for Redis to be ready at ${REDIS_HOST}:${REDIS_PORT}..."
while ! nc -z ${REDIS_HOST} ${REDIS_PORT}; do sleep 1; done
echo "Redis is ready!"

# Test Redis connection with password if provided
if [ -n "$REDIS_PASSWORD" ]; then
    echo "Testing Redis connection with password..."
    redis-cli -h ${REDIS_HOST} -p ${REDIS_PORT} -a ${REDIS_PASSWORD} ping
else
    echo "Testing Redis connection without password..."
    redis-cli -h ${REDIS_HOST} -p ${REDIS_PORT} ping
fi
echo "Collecting static files..."
python manage.py collectstatic --noinput
echo "Running migrations..."
python manage.py migrate
echo "Running agent to tenant migration..."
python manage.py migrate_agents_to_tenants
echo "Creating test data..."
python manage.py create_test_data
echo "Starting ASGI server with WebSocket support..."
uvicorn backend.asgi:application --host 0.0.0.0 --port 8001 --workers 1 --ws websockets

