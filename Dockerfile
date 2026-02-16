FROM python:3.10-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    netcat-traditional \
    redis-tools \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install additional ASGI server for WebSocket support
RUN pip install --no-cache-dir uvicorn[standard] daphne

COPY . .


# Create directories for static and media files
RUN mkdir -p /app/staticfiles /app/media


# Create a script to start the ASGI server
RUN echo '#!/bin/bash\n\
    # Set default values for database and Redis if not provided\n\
    DB_HOST=${DB_HOST:-db}\n\
    DB_PORT=${DB_PORT:-5432}\n\
    REDIS_HOST=${REDIS_HOST:-redis}\n\
    REDIS_PORT=${REDIS_PORT:-6379}\n\
    REDIS_PASSWORD=${REDIS_PASSWORD:-}\n\
    \n\
    echo "Waiting for database to be ready at ${DB_HOST}:${DB_PORT}..."\n\
    while ! nc -z ${DB_HOST} ${DB_PORT}; do sleep 1; done\n\
    echo "Database is ready!"\n\
    echo "Waiting for Redis to be ready at ${REDIS_HOST}:${REDIS_PORT}..."\n\
    while ! nc -z ${REDIS_HOST} ${REDIS_PORT}; do sleep 1; done\n\
    echo "Redis is ready!"\n\
    \n\
    # Test Redis connection with password if provided\n\
    if [ -n "$REDIS_PASSWORD" ]; then\n\
    echo "Testing Redis connection with password..."\n\
    redis-cli -h ${REDIS_HOST} -p ${REDIS_PORT} -a ${REDIS_PASSWORD} ping\n\
    else\n\
    echo "Testing Redis connection without password..."\n\
    redis-cli -h ${REDIS_HOST} -p ${REDIS_PORT} ping\n\
    fi\n\
    \n\
    echo "Collecting static files..."\n\
    python manage.py collectstatic --noinput\n\
    echo "Running migrations..."\n\
    python manage.py migrate\n\
    echo "Running agent to tenant migration..."\n\
    python manage.py migrate_agents_to_tenants\n\
    echo "Creating test data..."\n\
    python manage.py create_test_data\n\
    echo "Starting ASGI server with WebSocket support..."\n\
    uvicorn backend.asgi:application --host 0.0.0.0 --port 8001 --workers 1 --ws websockets\n\
    ' > /app/start_asgi.sh && chmod +x /app/start_asgi.sh

# Create a script to start the traditional WSGI server (fallback)
RUN echo '#!/bin/bash\n\
    # Set default values for database and Redis if not provided\n\
    DB_HOST=${DB_HOST:-db}\n\
    DB_PORT=${DB_PORT:-5432}\n\
    REDIS_HOST=${REDIS_HOST:-redis}\n\
    REDIS_PORT=${REDIS_PORT:-6379}\n\
    REDIS_PASSWORD=${REDIS_PASSWORD:-}\n\
    \n\
    echo "Waiting for database to be ready at ${DB_HOST}:${DB_PORT}..."\n\
    while ! nc -z ${DB_HOST} ${DB_PORT}; do sleep 1; done\n\
    echo "Database is ready!"\n\
    echo "Waiting for Redis to be ready at ${REDIS_HOST}:${REDIS_PORT}..."\n\
    while ! nc -z ${REDIS_HOST} ${REDIS_PORT}; do sleep 1; done\n\
    echo "Redis is ready!"\n\
    \n\
    # Test Redis connection with password if provided\n\
    if [ -n "$REDIS_PASSWORD" ]; then\n\
    echo "Testing Redis connection with password..."\n\
    redis-cli -h ${REDIS_HOST} -p ${REDIS_PORT} -a ${REDIS_PASSWORD} ping\n\
    else\n\
    echo "Testing Redis connection without password..."\n\
    redis-cli -h ${REDIS_HOST} -p ${REDIS_PORT} ping\n\
    fi\n\
    \n\
    echo "Collecting static files..."\n\
    python manage.py collectstatic --noinput\n\
    echo "Running migrations..."\n\
    python manage.py migrate\n\
    echo "Running agent to tenant migration..."\n\
    python manage.py migrate_agents_to_tenants\n\
    echo "Creating test data..."\n\
    python manage.py create_test_data\n\
    echo "Starting Gunicorn..."\n\
    gunicorn --bind 0.0.0.0:8001 --workers 3 --timeout 120 --access-logfile - --error-logfile - backend.wsgi:application\n\
    ' > /app/start_wsgi.sh && chmod +x /app/start_wsgi.sh

EXPOSE 8001

CMD ["/app/start_asgi.sh"]