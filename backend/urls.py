from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include('core.urls')),
    path('api/v1/', include('sales.urls')),
    path('api/v1/', include('inventory.urls')),
    path('api/v1/', include('suppliers.urls')),
    path('api/v1/', include('alerts.urls')),
    path('api/v1/', include('customers.urls')),
    path('api/v1/', include('orders.urls')),

    # Schema and docs
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('swagger/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]
