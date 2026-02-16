from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiExample, OpenApiResponse
from django.db.models import Q
from .models import User, Role, StaffInvitation
from .serializers import (
    UserSerializer, RoleSerializer, StaffInvitationSerializer,
    UserProfileUpdateSerializer
)
from core.permissions import IsAdminOrStoreUser, StoreAccessMixin
from .services import StaffInvitationService
from datetime import timedelta
import uuid


@extend_schema(
    tags=['Roles'],
    description="ViewSet for managing user roles. Provides read-only access to role information."
)
class RoleViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Role.objects.filter(is_active=True)
    serializer_class = RoleSerializer

    @extend_schema(
        description="List all available roles",
        responses={
            200: OpenApiResponse(
                description="List of roles retrieved successfully",
                response=RoleSerializer,
                examples=[
                    OpenApiExample(
                        name="Roles List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "name": "Admin",
                                "code": "ADMIN",
                                "description": "Full system access",
                                "permissions": ["all"]
                            },
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440001",
                                "name": "Manager",
                                "code": "MANAGER",
                                "description": "Store management access",
                                "permissions": ["store_management", "inventory", "sales"]
                            }
                        ],
                        response_only=True
                    )
                ]
            )
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description="Get role details by code",
        responses={
            200: OpenApiResponse(
                description="Role details retrieved successfully",
                response=RoleSerializer,
                examples=[
                    OpenApiExample(
                        name="Role Details Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "name": "Admin",
                            "code": "ADMIN",
                            "description": "Full system access",
                            "permissions": ["all"]
                        },
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - Role not found")
        }
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


@extend_schema(
    tags=['Users'],
    description="ViewSet for managing users. Provides CRUD operations for user management."
)
class UserViewSet(StoreAccessMixin, viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAdminOrStoreUser]

    def get_queryset(self):
        queryset = super().get_queryset().select_related('tenant', 'role')
        return self.filter_by_store_access(queryset)

    @extend_schema(
        description="List all users in accessible stores",
        responses={
            200: OpenApiResponse(
                description="List of users retrieved successfully",
                response=UserSerializer,
                examples=[
                    OpenApiExample(
                        name="Users List Example",
                        value={
                            "count": 10,
                            "next": None,
                            "previous": None,
                            "results": [
                                {
                                    "id": "550e8400-e29b-41d4-a716-446655440000",
                                    "email": "john.doe@example.com",
                                    "first_name": "John",
                                    "last_name": "Doe",
                                    "role": "550e8400-e29b-41d4-a716-446655440001",
                                    "role_name": "Manager",
                                    "is_active": True,
                                    "stores": [
                                        {
                                            "id": "550e8400-e29b-41d4-a716-446655440002",
                                            "name": "Main Store",
                                            "assigned_at": "2024-01-15T10:30:00Z"
                                        }
                                    ]
                                }
                            ]
                        },
                        response_only=True
                    )
                ]
            )
        },
        parameters=[
            OpenApiParameter(name='is_active', description='Filter by active status', required=False, type=bool, location=OpenApiParameter.QUERY),
            OpenApiParameter(name='role', description='Filter by role', required=False, type=str, location=OpenApiParameter.QUERY),
            OpenApiParameter(name='store', description='Filter by store', required=False, type=str, location=OpenApiParameter.QUERY),
        ]
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description="Create a new user with optional OAuth registration",
        request=UserSerializer,
        responses={
            201: OpenApiResponse(
                description="User created successfully",
                response=UserSerializer,
                examples=[
                    OpenApiExample(
                        name="User Create Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "email": "jane.smith@example.com",
                            "first_name": "Jane",
                            "last_name": "Smith",
                            "role": "550e8400-e29b-41d4-a716-446655440001",
                            "role_name": "Manager",
                            "is_active": True,
                            "oauth_registration": {
                                "success": True,
                                "uuid": "0fbb62ef-946d-4645-ba29-ad17751a92b0",
                                "user_id": "12345"
                            }
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid user data or OAuth registration failed")
        }
    )
    def create(self, request, *args, **kwargs):
        """Create user with optional OAuth registration"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Check if OAuth registration is requested
        register_with_oauth = request.data.get('register_with_oauth', False)
        
        if register_with_oauth:
            # Use the service to create user with OAuth registration
            user_data = serializer.validated_data.copy()
            user_data['name'] = f"{user_data.get('first_name', '')} {user_data.get('last_name', '')}".strip()
            
            result = StaffInvitationService.create_invitation_with_oauth_registration(
                invitation_data=user_data,
                invited_by=request.user
            )
            
            if result['success']:
                # Return the created user and OAuth info
                # user_serializer = UserSerializer(result['user'])
                return Response({
                    'message': 'User created with OAuth registration successfully',
                    # 'user': user_serializer.data
                   
                }, status=status.HTTP_201_CREATED)
            else:
                return Response({
                    'error': 'Failed to create user with OAuth registration',
                    'details': result['error']
                }, status=status.HTTP_400_BAD_REQUEST)
        else:
            # Create user without OAuth registration (existing behavior)
            return super().create(request, *args, **kwargs)

    @extend_schema(
        description="Get user details",
        responses={
            200: OpenApiResponse(
                description="User details retrieved successfully",
                response=UserSerializer,
                examples=[
                    OpenApiExample(
                        name="User Details Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "email": "john.doe@example.com",
                            "first_name": "John",
                            "last_name": "Doe",
                            "role": "550e8400-e29b-41d4-a716-446655440001",
                            "role_name": "Manager",
                            "is_active": True,
                            "stores": [
                                {
                                    "id": "550e8400-e29b-41d4-a716-446655440002",
                                    "name": "Main Store",
                                    "assigned_at": "2024-01-15T10:30:00Z"
                                }
                            ]
                        },
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - User not found")
        }
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(
        description="Update user information",
        request=UserProfileUpdateSerializer,
        responses={
            200: OpenApiResponse(
                description="User updated successfully",
                response=UserSerializer,
                examples=[
                    OpenApiExample(
                        name="User Update Example",
                        value={
                            "id": "550e8400-e29b-41d4-a716-446655440000",
                            "email": "john.doe@example.com",
                            "first_name": "John",
                            "last_name": "Doe",
                            "role": "550e8400-e29b-41d4-a716-446655440001",
                            "role_name": "Manager",
                            "is_active": True
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid update data"),
            404: OpenApiResponse(description="Not Found - User not found")
        }
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @extend_schema(
        description="Deactivate a user",
        responses={
            200: OpenApiResponse(
                description="User deactivated successfully",
                examples=[
                    OpenApiExample(
                        name="User Deactivate Example",
                        value={
                            "message": "User deactivated successfully",
                            "user_id": "550e8400-e29b-41d4-a716-446655440000"
                        },
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - User not found")
        }
    )
    @action(detail=True, methods=['post'])
    def deactivate(self, request, pk=None):
        user = self.get_object()
        user.is_active = False
        user.save()
        return Response({
            'message': 'User deactivated successfully',
            'user_id': str(user.id)
        })

    @extend_schema(
        description="Activate a user",
        responses={
            200: OpenApiResponse(
                description="User activated successfully",
                examples=[
                    OpenApiExample(
                        name="User Activate Example",
                        value={
                            "message": "User activated successfully",
                            "user_id": "550e8400-e29b-41d4-a716-446655440000"
                        },
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - User not found")
        }
    )
    @action(detail=True, methods=['post'])
    def activate(self, request, pk=None):
        user = self.get_object()
        user.is_active = True
        user.save()
        return Response({
            'message': 'User activated successfully',
            'user_id': str(user.id)
        })

    @extend_schema(
        description="Get user's assigned stores",
        responses={
            200: OpenApiResponse(
                description="User stores retrieved successfully",
                examples=[
                    OpenApiExample(
                        name="User Stores Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "name": "Main Store",
                                "address": "123 Main St",
                                "phone": "+1234567890",
                                "assigned_at": "2024-01-15T10:30:00Z"
                            }
                        ],
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - User not found")
        }
    )
    @action(detail=True, methods=['get'])
    def stores(self, request, pk=None):
        user = self.get_object()
        stores = []
        for store in user.stores.all():
            user_store = user.userstore_set.filter(store=store).first()
            stores.append({
                'id': str(store.id),
                'name': store.name,
                'address': store.address,
                'phone': store.phone,
                'assigned_at': user_store.assigned_at.isoformat() if user_store else None
            })
        return Response(stores)




@extend_schema(
    tags=['Staff Invitations'],
    description="ViewSet for managing staff invitations. Provides CRUD operations for invitation management."
)
class StaffInvitationViewSet(viewsets.ModelViewSet):
    queryset = StaffInvitation.objects.all()
    serializer_class = StaffInvitationSerializer

    def get_queryset(self):
        user = self.request.user
        if hasattr(user, 'tenant') and user.tenant:
            return StaffInvitation.objects.filter(
                Q(tenant=user.tenant) | Q(invited_by=user)
            )
        return StaffInvitation.objects.all()

    @extend_schema(
        description="List all staff invitations",
        responses={
            200: OpenApiResponse(
                description="List of invitations retrieved successfully",
                response=StaffInvitationSerializer,
                examples=[
                    OpenApiExample(
                        name="Invitations List Example",
                        value=[
                            {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "email": "new.staff@example.com",
                                "role": "550e8400-e29b-41d4-a716-446655440001",
                                "role_name": "Manager",
                                "invited_by": "550e8400-e29b-41d4-a716-446655440002",
                                "invited_by_name": "John Doe",
                                "status": "PENDING",
                                "expires_at": "2024-02-15T10:30:00Z",
                                "created_at": "2024-01-15T10:30:00Z"
                            }
                        ],
                        response_only=True
                    )
                ]
            )
        }
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(
        description="Create a new staff invitation with OAuth registration",
        request=StaffInvitationSerializer,
        responses={
            201: OpenApiResponse(
                description="Staff invitation created and user registered successfully",
                examples=[
                    OpenApiExample(
                        name="Invitation Create Example",
                        value={
                            "message": "Staff invitation created and user registered successfully",
                            "user": {
                                "id": "550e8400-e29b-41d4-a716-446655440000",
                                "email": "new.staff@example.com",
                                "first_name": "John",
                                "last_name": "Doe",
                                "role": "manager",
                                "role_name": "Manager",
                                "is_active": True
                            },
                            "invitation_id": "550e8400-e29b-41d4-a716-446655440001",
                            "oauth_registration": {
                                "success": True,
                                "user_id": "12345",
                                "uuid": "0fbb62ef-946d-4645-ba29-ad17751a92b0"
                            }
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid invitation data or OAuth registration failed")
        }
    )
    def create(self, request, *args, **kwargs):
        """Create staff invitation with OAuth registration"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Use the service to create invitation with OAuth registration
        result = StaffInvitationService.create_invitation_with_oauth_registration(
            invitation_data=serializer.validated_data,
            invited_by=request.user
        )
        
        if result['success']:
            # Return the created user and invitation info
            user_serializer = UserSerializer(result['user'])
            return Response({
                'message': 'Staff invitation created and user registered successfully',
                'user': user_serializer.data,
                'invitation_id': str(result['invitation'].id),
                
            }, status=status.HTTP_201_CREATED)
        else:
            return Response({
                'error': 'Failed to create invitation',
                'details': result['error']
            }, status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        description="Accept a staff invitation",
        responses={
            200: OpenApiResponse(
                description="Invitation accepted successfully",
                examples=[
                    OpenApiExample(
                        name="Invitation Accept Example",
                        value={
                            "message": "Invitation accepted successfully",
                            "user_id": "550e8400-e29b-41d4-a716-446655440000",
                            "invitation_id": "550e8400-e29b-41d4-a716-446655440001"
                        },
                        response_only=True
                    )
                ]
            ),
            400: OpenApiResponse(description="Bad Request - Invalid acceptance data"),
            404: OpenApiResponse(description="Not Found - Invitation not found")
        }
    )
    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        invitation = self.get_object()
        # Implementation for accepting invitation
        return Response({
            'message': 'Invitation accepted successfully',
            'invitation_id': str(invitation.id)
        })

    @extend_schema(
        description="Cancel a staff invitation",
        responses={
            200: OpenApiResponse(
                description="Invitation cancelled successfully",
                examples=[
                    OpenApiExample(
                        name="Invitation Cancel Example",
                        value={
                            "message": "Invitation cancelled successfully",
                            "invitation_id": "550e8400-e29b-41d4-a716-446655440000"
                        },
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - Invitation not found")
        }
    )
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        invitation = self.get_object()
        invitation.status = 'CANCELLED'
        invitation.save()
        return Response({
            'message': 'Invitation cancelled successfully',
            'invitation_id': str(invitation.id)
        })

    @extend_schema(
        description="Resend a staff invitation",
        responses={
            200: OpenApiResponse(
                description="Invitation resent successfully",
                examples=[
                    OpenApiExample(
                        name="Invitation Resend Example",
                        value={
                            "message": "Invitation resent successfully",
                            "invitation_id": "550e8400-e29b-41d4-a716-446655440000",
                            "new_expires_at": "2024-02-15T10:30:00Z"
                        },
                        response_only=True
                    )
                ]
            ),
            404: OpenApiResponse(description="Not Found - Invitation not found")
        }
    )
    @action(detail=True, methods=['post'])
    def resend(self, request, pk=None):
        invitation = self.get_object()
        # Implementation for resending invitation
        return Response({
            'message': 'Invitation resent successfully',
            'invitation_id': str(invitation.id)
        })
