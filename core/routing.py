from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(
        r'ws/checkout/(?P<checkout_session_id>[^/]+)/$',
        consumers.SubscriptionCheckoutConsumer.as_asgi()
    ),
]
