import os
from dotenv import load_dotenv
load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-+q7@v!b$0^s')
DEBUG = os.environ.get('DEBUG', 'True') == 'True'
# Get allowed hosts from environment or use default
default_hosts = [
    'localhost',
    '127.0.0.1',
    '0.0.0.0',
   
]
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', ','.join(default_hosts)).split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'corsheaders',
    'drf_spectacular',
    'channels',
    'core',
    'inventory',
    'sales',
    'users',
    'suppliers',
    'alerts',
    'customers',
    'orders',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Add WhiteNoise for static files
    'core.middleware.AuthenticationMiddleware',
    'core.middleware.TenantContextMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'core.middleware.CSRFExemptMiddleware',  # Custom CSRF exempt middleware
    'django.middleware.csrf.CsrfViewMiddleware',
    'core.middleware.StoreContextMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'core.middleware.StoreContextValidationMiddleware',
    'core.middleware.SubscriptionLimitMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]




ROOT_URLCONF = 'backend.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'backend.wsgi.application'

# Channels Configuration
ASGI_APPLICATION = 'backend.asgi.application'

# Channel Layers Configuration (using in-memory backend for development)
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels.layers.InMemoryChannelLayer',
    },
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_L10N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# Media files configuration
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

# WhiteNoise Configuration for static files
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# WhiteNoise settings
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = True
WHITENOISE_MAX_AGE = 31536000  # 1 year in seconds

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Custom User Model
AUTH_USER_MODEL = 'users.User'

# CORS Configuration
CORS_ALLOW_ALL_ORIGINS = True  # For development only
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:8001",
    "http://127.0.0.1:8001",
    "http://localhost:5000",
    "http://127.0.0.1:5000",
    "http://localhost:5001",
    "http://127.0.0.1:5001",
    # Payment Gateway domains
    "https://pay.ohospital.health",
    "https://api.pay.ohospital.health",
    "https://gateway.ohospital.health",
    "http://localhost:8005",
    "http://127.0.0.1:8005",
]
CORS_ALLOWED_ORIGIN_REGEXES = [
    r"^http://localhost:\d+$",
    r"^http://127.0.0.1:\d+$",
]

# CSRF Configuration
CSRF_TRUSTED_ORIGINS = os.environ.get('CSRF_TRUSTED_ORIGINS', 'http://localhost:3000,http://127.0.0.1:3000,http://localhost:8001,http://127.0.0.1:8001').split(',')

CORS_ALLOW_METHODS = [
    'DELETE',
    'GET',
    'OPTIONS',
    'PATCH',
    'POST',
    'PUT',
]
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
    'x-store-code',
    'x-tenant-id',
    # Webhook-specific headers
    'x-signature',
    'x-timestamp',
    'x-webhook-signature',
    'x-webhook-timestamp',
    'x-api-key',
    'x-gateway-signature',
    'x-gateway-timestamp',
]

# External Auth Configuration
EXTERNAL_AUTH_URL = os.environ['EXTERNAL_AUTH_URL']
AUTH_USERINFO_URL = os.environ.get('AUTH_USERINFO_URL', 'http://localhost:8000/auth/user-info/')
AUTH_TOKEN_VERIFY_URL = os.environ['AUTH_TOKEN_VERIFY_URL']
AUTH_CLIENT_ID = os.environ['AUTH_CLIENT_ID']
AUTH_CLIENT_SECRET = os.environ['AUTH_CLIENT_SECRET']

# OAuth Server Configuration
OAUTH_SERVER_URL = os.environ.get('OAUTH_SERVER_URL', 'http://localhost:8000')

# Store Context Configuration
STORE_CONTEXT_HEADER = 'X-Store-Code'
STORE_CONTEXT_CACHE_TIMEOUT = 3600  # 1 hour in seconds

# Authentication exempt endpoints (no user authentication required)
AUTHENTICATION_EXEMPT_ENDPOINTS = [
    # Webhook endpoints (external service calls)
    '/api/v1/webhooks/payments/',
    '/api/v1/webhooks/health/',
    
    # Health check endpoints
    '/health/',
    '/api/health/',
    
    # Authentication and auth status endpoints
    '/api/v1/auth/status/',
    '/api/v1/signup/',
]

# CSRF exempt endpoints (external service calls)
CSRF_EXEMPT_ENDPOINTS = [
    '/api/v1/webhooks/payments/',
    '/api/v1/webhooks/health/',
]

STORE_CONTEXT_EXEMPT_ENDPOINTS = [
    # Authentication and setup endpoints
    '/api/v1/signup/',
    '/api/v1/auth/status/',
    '/api/v1/user/profile/',
    '/api/v1/users/profile/',
    '/api/v1/usage/tracking/',
    
    # Billing endpoints (tenant-level operations)
    '/api/v1/billing/calculate/',
    '/api/v1/billing/invoice/',
    '/api/v1/billing/history/',
    '/api/v1/billing/upcoming/',
    '/api/v1/billing/payment/',
    '/api/v1/billing/invoices/',
    '/api/v1/billing/expiring/',
    '/api/v1/billing/dashboard/',
    
    # Unified checkout and subscription management endpoints (tenant-level operations)
    '/api/v1/checkout/create-session/',
    '/api/v1/checkout/confirm-payment/',
    '/api/v1/checkout/session-details/',
    '/api/v1/checkout/renewal-status/',
    '/api/v1/checkout/',
    '/api/v1/subscription/upgrade-options/',
    '/api/v1/subscription/cancel/',
    '/api/v1/subscription/auto-renewal/',
    

    
    # Core management endpoints (tenant-level operations)
    '/api/v1/tenants/',
    '/api/v1/roles/',
    '/api/v1/subscription-plans/',
    '/api/v1/public/subscription-plans/',
    '/api/v1/tenant-subscriptions/',
    '/api/v1/subscription-payments/',
    '/api/v1/store-context/',
    
    # User management endpoints (tenant-level operations)
    '/api/v1/users/users/',
    '/api/v1/users/roles/',
    '/api/v1/users/invitations/',
    
    # Supplier management endpoints (tenant-level operations)
    '/api/v1/suppliers/',
    '/api/v1/purchase-orders/',
    '/api/v1/purchase-order-items/',
    
    # Customer management endpoints (tenant-level operations)
    '/api/v1/customers/',
    '/api/v1/customer-payments/',
    
    # Webhook endpoints (external service calls)
    '/api/v1/webhooks/payments/',
    '/api/v1/webhooks/health/',
    
    # Health check endpoint
    '/api/v1/health/',
    
    # WebSocket endpoints (real-time connections)
    '/ws/',
    
    # Schema and documentation endpoints
    '/api/schema/',
    '/swagger/',
    '/redoc/',
    '/admin/',
]

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'core.authentication.OAuth2Authentication',
        'core.authentication.SignupRequiredAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'core.permissions.ExemptEndpointPermission',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 50,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}



DATABASES = {
    'default': {
        'ENGINE': 'django_tenants.postgresql_backend',
        'NAME': os.environ['DB_NAME'],
        'USER': os.environ['DB_USER'],
        'PASSWORD': os.environ['DB_PASSWORD'],
        'HOST': os.environ['DB_HOST'],
        'PORT': os.environ['DB_PORT'],
    }
}


SPECTACULAR_SETTINGS = {
    'TITLE': 'Pharmacy Management System API',
    'DESCRIPTION': """
# Pharmacy Management System API Documentation

This API provides comprehensive functionality for managing a pharmacy system including:

## Core Features
- **Authentication & Authorization**: OAuth2-based authentication with tenant management
- **Inventory Management**: Medicine tracking, batch management, stock transfers
- **Sales Operations**: Point-of-sale transactions, returns, payment processing
- **Supplier Management**: Purchase orders, supplier relationships, order tracking
- **Alert System**: Low stock warnings, expiry notifications, system alerts
""",
    'VERSION': 'v1',
    'CONTACT': {
        'name': 'Pharmacy Support',
        'email': 'support@pharmacy.com',
        'url': 'https://www.pharmacy.com/support',
    },
    'LICENSE': {
        'name': 'Proprietary License',
        'url': 'https://www.pharmacy.com/license',
    },
    'SERVE_INCLUDE_SCHEMA': False,
    'SCHEMA_PATH_PREFIX': '/api/v1',
    'COMPONENT_SPLIT_REQUEST': True,
    'SECURITY': [{'Bearer': []}],
    'AUTHENTICATION_WHITELIST': [],
}

# Redis Configuration
REDIS_HOST = os.environ.get('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.environ.get('REDIS_PORT', '6379'))
REDIS_PASSWORD = os.environ.get('REDIS_PASSWORD', None)

# Build Redis URLs with password if provided
if REDIS_PASSWORD:
    REDIS_URL = f'redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}'
else:
    REDIS_URL = f'redis://{REDIS_HOST}:{REDIS_PORT}'

# Celery Configuration
CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', f'{REDIS_URL}/0')
CELERY_RESULT_BACKEND = os.environ.get('CELERY_RESULT_BACKEND', f'{REDIS_URL}/0')

# Celery Beat Schedule for Automated Billing
CELERY_BEAT_SCHEDULE = {
    # Daily tasks
    'calculate-upcoming-bills-daily': {
        'task': 'core.tasks.calculate_upcoming_bills',
        'schedule': 86400.0,  # 24 hours
    },
    'check-expiring-subscriptions-daily': {
        'task': 'core.tasks.check_expiring_subscriptions',
        'schedule': 86400.0,  # 24 hours
    },
    'process-overdue-payments-daily': {
        'task': 'core.tasks.process_overdue_payments',
        'schedule': 86400.0,  # 24 hours
    },
    'generate-renewal-invoices-daily': {
        'task': 'core.tasks.generate_renewal_invoices',
        'schedule': 86400.0,  # 24 hours
    },
    
    # Hourly tasks
    'cleanup-expired-checkout-sessions-hourly': {
        'task': 'core.tasks.cleanup_expired_checkout_sessions',
        'schedule': 3600.0,  # 1 hour
    },
    
    # Weekly tasks
    'generate-billing-reports-weekly': {
        'task': 'core.tasks.generate_billing_reports',
        'schedule': 604800.0,  # 7 days
    },
    
    # Monthly tasks
    'generate-monthly-invoices': {
        'task': 'core.tasks.generate_monthly_invoices',
        'schedule': 2592000.0,  # 30 days (approximately monthly)
    },
    'cleanup-old-billing-data-monthly': {
        'task': 'core.tasks.cleanup_old_billing_data',
        'schedule': 2592000.0,  # 30 days
    },
}

# Celery Task Settings
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TIMEZONE = 'UTC'
CELERY_ENABLE_UTC = True

# Task routing
CELERY_TASK_ROUTES = {
    'core.tasks.*': {'queue': 'billing'},
}

# Task result expiration
CELERY_TASK_RESULT_EXPIRES = 3600  # 1 hour

# Worker settings
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_WORKER_MAX_TASKS_PER_CHILD = 1000

# Subscription Payment Service Configuration
SUBSCRIPTION_PAYMENT_SERVICE_URL = os.environ.get('SUBSCRIPTION_PAYMENT_SERVICE_URL', 'http://localhost:8005')
SUBSCRIPTION_PAYMENT_SERVICE_TIMEOUT = int(os.environ.get('SUBSCRIPTION_PAYMENT_SERVICE_TIMEOUT', '30'))

# Webhook Security Configuration (for incoming webhooks from payment service)
# The webhook key will be auto-generated if not set in environment
WEBHOOK_SECRET_KEY = os.environ.get('WEBHOOK_SECRET_KEY', 'your-webhook-secret-key')

# Payment Method Configuration
PAYMENT_METHODS = {
    'wallet': {
        'enabled': True,
        'name': 'Wallet',
        'description': 'Pay using wallet balance'
    },
    'mpesa': {
        'enabled': True,
        'name': 'M-Pesa',
        'description': 'Pay using M-Pesa mobile money',
        'requires_phone': True
    },
    'card': {
        'enabled': True,
        'name': 'Card Payment',
        'description': 'Pay using credit/debit card'
    }
}

# Payment Service API Configuration
PAYMENT_SERVICE_API_KEY = os.environ.get('PAYMENT_SERVICE_API_KEY', '')
PAYMENT_SERVICE_API_SECRET = os.environ.get('PAYMENT_SERVICE_API_SECRET', '')

# Logging Configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
        'request': {
            'format': '🌐 {levelname} {asctime} {message}',
            'style': '{',
        },
        'websocket': {
            'format': '🔌 {levelname} {asctime} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': '/tmp/django_auth_debug.log',
            'formatter': 'verbose',
        },
        'request_console': {
            'class': 'logging.StreamHandler',
            'formatter': 'request',
        },
        'websocket_console': {
            'class': 'logging.StreamHandler',
            'formatter': 'websocket',
        },
    },
    'loggers': {
        'core.authentication': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'core.permissions': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'core.middleware': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'core.consumers': {
            'handlers': ['websocket_console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'core.websocket_auth': {
            'handlers': ['websocket_console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'core.views': {
            'handlers': ['request_console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['request_console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'uvicorn.access': {
            'handlers': ['request_console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
