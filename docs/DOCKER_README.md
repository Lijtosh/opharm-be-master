# Docker Deployment Guide

This guide explains how to deploy the Pharmacy Backend with WebSocket support using Docker and Docker Compose.

## 🏗️ Architecture

The Docker setup includes:

- **PostgreSQL**: Database for the application
- **Redis**: Channel layer backend for WebSocket support
- **Django ASGI Server**: Uvicorn server with WebSocket support
- **Celery**: Background task processing
- **Nginx**: Reverse proxy (production only)

## 📋 Prerequisites

- Docker and Docker Compose installed
- At least 2GB RAM available
- Ports 8001, 5431, 6379 available

## 🚀 Quick Start

### 1. Environment Setup

Create a `.env` file in the project root:

```bash
# Database
POSTGRES_DB=pharmacy
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password

# Django
SECRET_KEY=your_django_secret_key
DEBUG=False
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# Authentication
EXTERNAL_AUTH_URL=https://your-auth-server.com
AUTH_CLIENT_ID=your_client_id
AUTH_CLIENT_SECRET=your_client_secret

# WebSocket
WEBHOOK_SECRET_KEY=your_webhook_secret_key

# Redis
REDIS_HOST=redis
REDIS_PORT=6379
```

### 2. Development Deployment

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f pharmacy_be

# Stop services
docker-compose down
```

### 3. Production Deployment

```bash
# Start with production configuration
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# View logs
docker-compose -f docker-compose.yml -f docker-compose.prod.yml logs -f
```

## 🔧 Configuration

### Development vs Production

| Feature     | Development | Production       |
| ----------- | ----------- | ---------------- |
| Debug Mode  | Enabled     | Disabled         |
| Auto-reload | Yes         | No               |
| Workers     | 1           | 4                |
| Logging     | Verbose     | Info             |
| CORS        | All origins | Restricted       |
| SSL         | No          | Yes (with Nginx) |

### Environment Variables

| Variable             | Description           | Default               |
| -------------------- | --------------------- | --------------------- |
| `POSTGRES_DB`        | Database name         | `pharmacy`            |
| `POSTGRES_USER`      | Database user         | `postgres`            |
| `POSTGRES_PASSWORD`  | Database password     | Required              |
| `SECRET_KEY`         | Django secret key     | Required              |
| `DEBUG`              | Debug mode            | `False`               |
| `ALLOWED_HOSTS`      | Allowed hosts         | `localhost,127.0.0.1` |
| `REDIS_HOST`         | Redis host            | `redis`               |
| `REDIS_PORT`         | Redis port            | `6379`                |
| `WEBHOOK_SECRET_KEY` | WebSocket webhook key | Auto-generated        |

## 🌐 WebSocket Configuration

### WebSocket Endpoints

- **Development**: `ws://localhost:8001/ws/checkout/{session_id}/`
- **Production**: `wss://your-domain.com/ws/checkout/{session_id}/`

### Nginx WebSocket Proxy

The Nginx configuration includes proper WebSocket proxy settings:

```nginx
location /ws/ {
    proxy_pass http://django;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_read_timeout 86400;
    proxy_buffering off;
}
```

## 📊 Monitoring

### Health Checks

All services include health checks:

```bash
# Check service health
docker-compose ps

# View health check logs
docker-compose logs pharmacy_be | grep health
```

### Logs

```bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f pharmacy_be
docker-compose logs -f redis
docker-compose logs -f db
```

### Debugging Tools

Development mode includes debugging tools:

- **Redis Commander**: http://localhost:8081
- **pgAdmin**: http://localhost:8080 (admin@pharmacy.com / admin123)

## 🔒 Security

### Production Security Checklist

- [ ] Change default passwords
- [ ] Configure SSL certificates
- [ ] Set proper `ALLOWED_HOSTS`
- [ ] Disable debug mode
- [ ] Configure CORS properly
- [ ] Set secure `SECRET_KEY`
- [ ] Configure firewall rules

### SSL Configuration

1. Place SSL certificates in `./ssl/` directory
2. Uncomment HTTPS server block in `nginx.conf`
3. Update `server_name` in Nginx configuration
4. Restart Nginx container

## 📈 Scaling

### Horizontal Scaling

```bash
# Scale Django application
docker-compose up -d --scale pharmacy_be=3

# Scale Celery workers
docker-compose up -d --scale celery_worker=2
```

### Load Balancing

The Nginx configuration supports multiple Django instances:

```nginx
upstream django {
    server pharmacy_be:8001;
    # Add more instances for load balancing
    # server pharmacy_be_2:8001;
    # server pharmacy_be_3:8001;
}
```

## 🛠️ Maintenance

### Database Backups

```bash
# Create backup
docker-compose exec db pg_dump -U postgres pharmacy > backup.sql

# Restore backup
docker-compose exec -T db psql -U postgres pharmacy < backup.sql
```

### Redis Persistence

Redis is configured with AOF (Append-Only File) persistence:

```bash
# Check Redis persistence
docker-compose exec redis redis-cli info persistence
```

### Updates

```bash
# Pull latest images
docker-compose pull

# Rebuild and restart
docker-compose up -d --build
```

## 🐛 Troubleshooting

### Common Issues

#### WebSocket Connection Failed

1. Check Redis is running:

   ```bash
   docker-compose exec redis redis-cli ping
   ```

2. Check Django logs:

   ```bash
   docker-compose logs pharmacy_be
   ```

3. Verify channel layers configuration:
   ```bash
   docker-compose exec pharmacy_be python manage.py shell
   >>> from channels.layers import get_channel_layer
   >>> channel_layer = get_channel_layer()
   ```

#### Database Connection Issues

1. Check database health:

   ```bash
   docker-compose exec db pg_isready -U postgres
   ```

2. Check environment variables:
   ```bash
   docker-compose exec pharmacy_be env | grep DB_
   ```

#### High Memory Usage

1. Monitor resource usage:

   ```bash
   docker stats
   ```

2. Optimize Redis memory:
   ```bash
   # In docker-compose.prod.yml
   command: redis-server --appendonly yes --maxmemory 256mb --maxmemory-policy allkeys-lru
   ```

### Performance Tuning

#### Django Settings

```python
# In backend/settings/docker.py
CONN_MAX_AGE = 60
OPTIMIZE_DB_QUERIES = True
```

#### Nginx Settings

```nginx
# In nginx.conf
worker_connections 1024;
keepalive_timeout 65;
gzip_comp_level 6;
```

## 📚 Additional Resources

- [Django Channels Documentation](https://channels.readthedocs.io/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Nginx WebSocket Proxy](http://nginx.org/en/docs/http/websocket.html)
- [Redis Documentation](https://redis.io/documentation)

## 🆘 Support

For issues related to:

- **Docker**: Check Docker and Docker Compose logs
- **WebSocket**: Verify Redis connection and channel layers
- **Database**: Check PostgreSQL logs and connection settings
- **Nginx**: Review Nginx error logs and configuration

## 📝 Changelog

### v1.0.0

- Initial Docker setup with WebSocket support
- Redis integration for channel layers
- Nginx reverse proxy configuration
- Health checks for all services
- Development and production configurations
