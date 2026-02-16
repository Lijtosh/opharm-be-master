# Pharmacy Backend

A Django-based pharmacy management system backend with custom multi-tenancy support.

## Docker Setup with Gunicorn

This project uses Docker with Gunicorn as the production WSGI server for better performance and reliability.

### Prerequisites

- Docker
- Docker Compose

### Environment Variables

Copy `env_template.txt` to `.env` and configure the following variables:

```bash
POSTGRES_DB=your_db_name
POSTGRES_USER=your_db_user
POSTGRES_PASSWORD=your_db_password
EXTERNAL_AUTH_URL=your_auth_url
AUTH_CLIENT_ID=your_client_id
AUTH_CLIENT_SECRET=your_client_secret
```

### Running with Docker

1. **Build and start the services:**

   ```bash
   docker-compose up --build
   ```

2. **Run in background:**

   ```bash
   docker-compose up -d --build
   ```

3. **Stop services:**

   ```bash
   docker-compose down
   ```

### Gunicorn Configuration

The application uses Gunicorn with the following configuration:

- **Workers**: 3 (configurable in `start.sh`)
- **Timeout**: 120 seconds
- **Port**: 8001
- **Bind**: 0.0.0.0:8001

### Startup Process

The `start.sh` script handles:

1. **Database connectivity check** - Waits for PostgreSQL to be ready
2. **Migrations** - Runs Django migrations for the database
3. **Gunicorn startup** - Starts the WSGI server with production settings

### Multi-Tenancy

This project uses a custom multi-tenancy implementation with PostgreSQL schemas:

- Each tenant has its own database schema
- Tenant context is managed through custom middleware
- Authentication and tenant switching handled by custom implementation

### Services

- **Backend**: Django application on port 8001
- **Database**: PostgreSQL 14 on port 5431

### Development vs Production

- **Development**: Use `python manage.py runserver` for local development
- **Production**: Use Docker with Gunicorn for production deployment

### Troubleshooting

1. **Database connection issues**: Check if PostgreSQL container is running
2. **Migration errors**: Ensure database is properly initialized
3. **Port conflicts**: Verify ports 8001 and 5431 are available

### Logs

View logs for the backend service:

```bash
docker-compose logs pharmacy_be
```

View logs for the database:

```bash
docker-compose logs db
```
