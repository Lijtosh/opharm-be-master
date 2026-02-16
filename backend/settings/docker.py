# """
# Docker-specific settings for the pharmacy backend.
# This file contains settings optimized for containerized deployment.
# """

# from .base import *

# # Use environment variables for database configuration
# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.postgresql',
#         'NAME': os.environ.get('DB_NAME', 'pharmacy'),
#         'USER': os.environ.get('DB_USER', 'postgres'),
#         'PASSWORD': os.environ.get('DB_PASSWORD', ''),
#         'HOST': os.environ.get('DB_HOST', 'db'),
#         'PORT': os.environ.get('DB_PORT', '5432'),
#     }
# }

# # Redis configuration for WebSocket support
# REDIS_HOST = os.environ.get('REDIS_HOST', 'redis')
# REDIS_PORT = int(os.environ.get('REDIS_PORT', '6379'))
# REDIS_PASSWORD = os.environ.get('REDIS_PASSWORD', None)

# # Build Redis URLs with password if provided
# if REDIS_PASSWORD:
#     REDIS_URL = f'redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}'
# else:
#     REDIS_URL = f'redis://{REDIS_HOST}:{REDIS_PORT}'

# # Channel layers configuration for WebSocket support
# CHANNEL_LAYERS = {
#     'default': {
#         'BACKEND': 'channels_redis.core.RedisChannelLayer',
#         'CONFIG': {
#             'hosts': [{
#                 'host': REDIS_HOST,
#                 'port': REDIS_PORT,
#                 'password': REDIS_PASSWORD,
#             }] if REDIS_PASSWORD else [(REDIS_HOST, REDIS_PORT)],
#         },
#     },
# }

# # Celery configuration
# CELERY_BROKER_URL = f'{REDIS_URL}/0'
# CELERY_RESULT_BACKEND = f'{REDIS_URL}/0'

# # Security settings for Docker
# DEBUG = os.environ.get('DEBUG', 'False').lower() == 'true'
# ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '*').split(',')

# # Static files configuration
# STATIC_ROOT = '/app/staticfiles'
# STATIC_URL = '/static/'

# # Logging configuration for Docker
# LOGGING = {
#     'version': 1,
#     'disable_existing_loggers': False,
#     'formatters': {
#         'verbose': {
#             'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
#             'style': '{',
#         },
#         'simple': {
#             'format': '{levelname} {message}',
#             'style': '{',
#         },
#     },
#     'handlers': {
#         'console': {
#             'class': 'logging.StreamHandler',
#             'formatter': 'verbose',
#         },
#     },
#     'root': {
#         'handlers': ['console'],
#         'level': 'INFO',
#     },
#     'loggers': {
#         'django': {
#             'handlers': ['console'],
#             'level': 'INFO',
#             'propagate': False,
#         },
#         'channels': {
#             'handlers': ['console'],
#             'level': 'INFO',
#             'propagate': False,
#         },
#         'core': {
#             'handlers': ['console'],
#             'level': 'INFO',
#             'propagate': False,
#         },
#     },
# }

# # WebSocket settings
# WEBHOOK_SECRET_KEY = os.environ.get('WEBHOOK_SECRET_KEY', 'your-webhook-secret-key')

# # CORS settings for Docker
# CORS_ALLOWED_ORIGINS = os.environ.get('CORS_ALLOWED_ORIGINS', '*').split(',')
# CORS_ALLOW_ALL_ORIGINS = os.environ.get('CORS_ALLOW_ALL_ORIGINS', 'True').lower() == 'true'

# # Cache configuration
# CACHES = {
#     'default': {
#         'BACKEND': 'django.core.cache.backends.redis.RedisCache',
#         'LOCATION': f'{REDIS_URL}/1',
#     }
# }

# # Session configuration
# SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
# SESSION_CACHE_ALIAS = 'default'

# # Performance optimizations for Docker
# CONN_MAX_AGE = 60
# OPTIMIZE_DB_QUERIES = True
