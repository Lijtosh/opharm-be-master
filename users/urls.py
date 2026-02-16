from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import UserViewSet, RoleViewSet, StaffInvitationViewSet

router = DefaultRouter()
router.register(r'users', UserViewSet,basename='users')
router.register(r'roles', RoleViewSet,basename='roles')
router.register(r'invitations', StaffInvitationViewSet,basename='invitations')

urlpatterns = [
    path('', include(router.urls)),
] 