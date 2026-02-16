# import os
# from pathlib import Path
# from decouple import config
# from dotenv import load_dotenv
# load_dotenv()

# BASE_DIR = Path(__file__).resolve().parent.parent.parent

# SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-+q7@v!b$0^s')
# DEBUG = os.environ.get('DEBUG', 'True') == 'True'
# ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '*').split(',')

# INSTALLED_APPS = [
#     'django.contrib.admin',
#     'django.contrib.auth',
#     'django.contrib.contenttypes',
#     'django.contrib.sessions',
#     'django.contrib.messages',
#     'django.contrib.staticfiles',
#     'rest_framework',
#     'corsheaders',
#     'drf_spectacular',
#     'core',
#     'inventory',
#     'sales',
#     'users',
#     'suppliers',
#     'alerts',
# ]

# MIDDLEWARE = [
#     'corsheaders.middleware.CorsMiddleware',
#     'django.middleware.security.SecurityMiddleware',
#     'core.middleware.TenantMiddleware',
#     'core.middleware.SubscriptionLimitMiddleware',
#     'django.contrib.sessions.middleware.SessionMiddleware',
#     'django.middleware.common.CommonMiddleware',
#     'django.middleware.csrf.CsrfViewMiddleware',
#     'django.contrib.auth.middleware.AuthenticationMiddleware',
#     'django.contrib.messages.middleware.MessageMiddleware',
#     'django.middleware.clickjacking.XFrameOptionsMiddleware',
# ]

# ROOT_URLCONF = 'pharmacy_system.urls'

# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.postgresql',
#         'NAME': config('DB_NAME'),
#         'USER': config('DB_USER'),
#         'PASSWORD': config('DB_PASSWORD'),
#         'HOST': config('DB_HOST', default='localhost'),
#         'PORT': config('DB_PORT', default='5432'),
#     }
# }

# REST_FRAMEWORK = {
#     'DEFAULT_AUTHENTICATION_CLASSES': [
#         'core.authentication.OAuth2Authentication',
#         'core.authentication.SignupRequiredAuthentication',
#     ],
#     'DEFAULT_PERMISSION_CLASSES': [
#         'rest_framework.permissions.IsAuthenticated',
#     ],
#     'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
#     'PAGE_SIZE': 50,
#     'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
# }

# STATIC_URL = '/static/'
# STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# SPECTACULAR_SETTINGS = {
#     'TITLE': 'Pharmacy Management System API',
#     'DESCRIPTION': """
# # Pharmacy Management System API Documentation

# This API provides comprehensive functionality for managing a pharmacy system including:

# ## Core Features
# - **Authentication & Authorization**: OAuth2-based authentication with tenant management
# - **Inventory Management**: Medicine tracking, batch management, stock transfers
# - **Sales Operations**: Point-of-sale transactions, returns, payment processing
# - **Supplier Management**: Purchase orders, supplier relationships, order tracking
# - **Alert System**: Low stock warnings, expiry notifications, system alerts
# """,
#     'VERSION': 'v1',
#     'CONTACT': {
#         'name': 'Pharmacy Support',
#         'email': 'support@pharmacy.com',
#         'url': 'https://www.pharmacy.com/support',
#     },
#     'LICENSE': {
#         'name': 'Proprietary License',
#         'url': 'https://www.pharmacy.com/license',
#     },
#     'SERVE_INCLUDE_SCHEMA': False,
#     'SCHEMA_PATH_PREFIX': '/api/v1',
#     'COMPONENT_SPLIT_REQUEST': True,
#     'SECURITY': [{'Bearer': []}],
#     'AUTHENTICATION_WHITELIST': [],
# }
