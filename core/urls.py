from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TenantViewSet, StoreViewSet, RoleViewSet, SubscriptionPlanViewSet, PublicSubscriptionPlanViewSet, TenantSubscriptionViewSet, SubscriptionPaymentViewSet, StoreContextViewSet, PaymentWebhookViewSet
from . import views
from . import webhook_handler

router = DefaultRouter()
router.register(r'tenants', TenantViewSet,basename='tenants')
router.register(r'stores', StoreViewSet,basename='stores')
router.register(r'roles', RoleViewSet,basename='roles')
router.register(r'subscription-plans', SubscriptionPlanViewSet, basename='subscriptionplan')
router.register(r'public/subscription-plans', PublicSubscriptionPlanViewSet, basename='public-subscriptionplan')
router.register(r'tenant-subscriptions', TenantSubscriptionViewSet, basename='tenantsubscription')
router.register(r'subscription-payments', SubscriptionPaymentViewSet, basename='subscriptionpayment')
router.register(r'store-context', StoreContextViewSet, basename='store-context')
router.register(r'payment-webhooks', PaymentWebhookViewSet, basename='payment-webhook')

urlpatterns = [
    path('', include(router.urls)),
    path('signup/', views.signup, name='signup'),
    path('auth/status/', views.auth_status, name='auth_status'),
    path('user/profile/', views.user_profile, name='user_profile'),
    path('usage/tracking/', views.usage_tracking, name='usage_tracking'),
    path('billing/calculate/', views.calculate_bill, name='calculate_bill'),
    path('billing/invoice/', views.generate_invoice, name='generate_invoice'),
    path('billing/history/', views.billing_history, name='billing_history'),
    path('billing/upcoming/', views.upcoming_bills, name='upcoming_bills'),
    # Removed billing/payment/ endpoint - using only checkout/confirm-payment/
    path('billing/invoices/', views.list_invoices, name='list_invoices'),
    path('billing/invoices/<uuid:invoice_id>/', views.get_invoice_detail, name='get_invoice_detail'),
    path('billing/expiring/', views.expiring_subscriptions, name='expiring_subscriptions'),
    path('billing/dashboard/', views.billing_dashboard, name='billing_dashboard'),
    # Unified checkout and subscription management endpoints
    path('checkout/create-session/', views.create_unified_checkout_session, name='create_unified_checkout_session'),
    path('checkout/process-payment/', views.process_unified_payment, name='process_unified_payment'),
    path('checkout/confirm-payment/', views.confirm_unified_payment, name='confirm_unified_payment'),
    path('checkout/session-details/', views.get_checkout_session_details, name='get_checkout_session_details'),
    path('checkout/renewal-status/', views.check_renewal_status, name='check_renewal_status'),
    path('subscription/upgrade-options/', views.get_upgrade_options, name='get_upgrade_options'),
    path('subscription/cancel/', views.cancel_subscription, name='cancel_subscription'),
    
    # Auto-renewal management endpoint
    path('subscription/auto-renewal/', views.manage_auto_renewal, name='manage_auto_renewal'),
    
    # Payment gateway webhook endpoints
    path('webhooks/payments/', webhook_handler.PaymentWebhookView.as_view(), name='payment_webhook'),
    path('webhooks/health/', webhook_handler.WebhookHealthCheckView.as_view(), name='webhook_health_check'),
    
    # WebSocket information endpoint
    path('checkout/<str:checkout_session_id>/websocket-info/', views.get_checkout_websocket_info, name='checkout_websocket_info'),
    
    # Health check endpoint
    path('health/', views.health_check, name='health_check'),
    
    # Manual payment status check endpoint
    path('checkout/check-payment-status/', views.check_payment_status, name='check_payment_status'),
    
    path('users/', include('users.urls')),
]