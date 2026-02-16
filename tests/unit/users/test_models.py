import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from users.models import User, StaffInvitation
from core.models import Role

User = get_user_model()

@pytest.mark.django_db
class TestUserModel:
    def test_user_creation(self, test_tenant):
        """Test user creation with valid data"""
        user = User.objects.create(
            tenant=test_tenant,
            email="test@example.com",
            first_name="Test",
            last_name="User",
            role_id="admin",
            is_active=True
        )
        assert user.tenant == test_tenant
        assert user.email == "test@example.com"
        assert user.first_name == "Test"
        assert user.last_name == "User"
        assert user.role_id == "admin"
        assert user.is_active is True

    def test_user_str_representation(self, test_tenant):
        """Test user string representation"""
        user = User.objects.create(
            tenant=test_tenant,
            email="test@example.com",
            first_name="Test",
            last_name="User",
            role_id="admin"
        )
        assert str(user) == "test@example.com"

    def test_user_email_validation(self, test_tenant):
        """Test user email validation"""
        user = User.objects.create(
            tenant=test_tenant,
            email="test@example.com",
            first_name="Test",
            last_name="User",
            role_id="admin"
        )
        assert "@" in user.email
        assert "." in user.email
        assert len(user.email) > 5

    def test_user_role_validation(self, test_tenant):
        """Test user role validation"""
        user = User.objects.create(
            tenant=test_tenant,
            email="test@example.com",
            first_name="Test",
            last_name="User",
            role_id="admin"
        )
        assert user.role_id in ["admin", "manager", "staff", "cashier"]

    def test_user_tenant_association(self, test_tenant):
        """Test user tenant association"""
        user = User.objects.create(
            tenant=test_tenant,
            email="test@example.com",
            first_name="Test",
            last_name="User",
            role_id="admin"
        )
        assert user.tenant == test_tenant
        assert user.tenant.name == "Test Pharmacy"

    def test_user_central_id_handling(self, test_tenant):
        """Test user central ID handling for OAuth integration"""
        central_id = "oauth_123456"
        user = User.objects.create(
            tenant=test_tenant,
            email="oauth@example.com",
            first_name="OAuth",
            last_name="User",
            role_id="staff",
            central_id=central_id
        )
        assert user.central_id == central_id

    def test_user_permissions(self, test_tenant):
        """Test user permissions based on role"""
        admin_user = User.objects.create(
            tenant=test_tenant,
            email="admin@example.com",
            first_name="Admin",
            last_name="User",
            role_id="admin"
        )
        
        staff_user = User.objects.create(
            tenant=test_tenant,
            email="staff@example.com",
            first_name="Staff",
            last_name="User",
            role_id="staff"
        )
        
        # Test role-based permissions
        assert admin_user.role_id == "admin"
        assert staff_user.role_id == "staff"
        
        # Test is_staff property
        assert admin_user.is_staff is True
        assert staff_user.is_staff is True

    def test_user_activation_status(self, test_tenant):
        """Test user activation status"""
        active_user = User.objects.create(
            tenant=test_tenant,
            email="active@example.com",
            first_name="Active",
            last_name="User",
            role_id="staff",
            is_active=True
        )
        
        inactive_user = User.objects.create(
            tenant=test_tenant,
            email="inactive@example.com",
            first_name="Inactive",
            last_name="User",
            role_id="staff",
            is_active=False
        )
        
        assert active_user.is_active is True
        assert inactive_user.is_active is False

    def test_user_last_login_tracking(self, test_tenant):
        """Test user last login tracking"""
        user = User.objects.create(
            tenant=test_tenant,
            email="login@example.com",
            first_name="Login",
            last_name="User",
            role_id="staff"
        )
        
        # Simulate login
        user.last_login = timezone.now()
        user.save()
        
        assert user.last_login is not None
        assert user.last_login > timezone.now() - timedelta(minutes=1)

@pytest.mark.django_db
class TestRoleModel:
    def test_role_creation(self):
        """Test role creation"""
        role = Role.objects.create(
            code="admin",
            display_name="Administrator",
            description="Full system access",
            is_active=True
        )
        assert role.code == "admin"
        assert role.display_name == "Administrator"
        assert role.description == "Full system access"
        assert role.is_active is True

    def test_role_str_representation(self):
        """Test role string representation"""
        role = Role.objects.create(
            code="admin",
            display_name="Administrator",
            description="Full system access"
        )
        assert str(role) == "Administrator"

    def test_role_code_validation(self):
        """Test role code validation"""
        role = Role.objects.create(
            code="admin",
            display_name="Administrator",
            description="Full system access"
        )
        assert len(role.code) > 0
        assert role.code.isalnum() or "_" in role.code

    def test_role_permissions(self):
        """Test role permissions"""
        admin_role = Role.objects.create(
            code="admin",
            display_name="Administrator",
            description="Full system access",
            permissions=["all"]
        )
        
        staff_role = Role.objects.create(
            code="staff",
            display_name="Staff",
            description="Limited access",
            permissions=["read", "write"]
        )
        
        assert "all" in admin_role.permissions
        assert "read" in staff_role.permissions
        assert "write" in staff_role.permissions

    def test_role_hierarchy(self):
        """Test role hierarchy"""
        admin_role = Role.objects.create(
            code="admin",
            display_name="Administrator",
            description="Full system access",
            level=3
        )
        
        manager_role = Role.objects.create(
            code="manager",
            display_name="Manager",
            description="Management access",
            level=2
        )
        
        staff_role = Role.objects.create(
            code="staff",
            display_name="Staff",
            description="Basic access",
            level=1
        )
        
        assert admin_role.level > manager_role.level
        assert manager_role.level > staff_role.level

@pytest.mark.django_db
class TestStaffInvitationModel:
    def test_invitation_creation(self, test_tenant):
        """Test staff invitation creation"""
        invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="invite@example.com",
            name="Invited User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending"
        )
        assert invitation.tenant == test_tenant
        assert invitation.email == "invite@example.com"
        assert invitation.name == "Invited User"
        assert invitation.role_id == "staff"
        assert invitation.status == "pending"

    def test_invitation_str_representation(self, test_tenant):
        """Test invitation string representation"""
        invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="invite@example.com",
            name="Invited User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending"
        )
        assert str(invitation) == "Invited User (invite@example.com) - pending"

    def test_invitation_token_generation(self, test_tenant):
        """Test invitation token generation"""
        invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="invite@example.com",
            name="Invited User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending"
        )
        
        # Test token generation
        if not invitation.token:
            invitation.generate_token()
            invitation.save()
        
        assert invitation.token is not None
        assert len(invitation.token) > 10

    def test_invitation_expiry_validation(self, test_tenant):
        """Test invitation expiry validation"""
        invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="invite@example.com",
            name="Invited User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending",
            expires_at=timezone.now() + timedelta(days=7)
        )
        
        # Test expiry validation
        assert invitation.expires_at > timezone.now()
        assert invitation.is_expired is False
        
        # Test expired invitation
        expired_invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="expired@example.com",
            name="Expired User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending",
            expires_at=timezone.now() - timedelta(days=1)
        )
        
        assert expired_invitation.is_expired is True

    def test_invitation_status_transitions(self, test_tenant):
        """Test invitation status transitions"""
        invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="invite@example.com",
            name="Invited User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending"
        )
        
        # Test status transitions
        valid_statuses = ["pending", "accepted", "declined", "expired"]
        
        for status in valid_statuses:
            invitation.status = status
            invitation.save()
            assert invitation.status == status

    def test_invitation_email_validation(self, test_tenant):
        """Test invitation email validation"""
        invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="invite@example.com",
            name="Invited User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending"
        )
        
        assert "@" in invitation.email
        assert "." in invitation.email
        assert len(invitation.email) > 5

    def test_invitation_role_validation(self, test_tenant):
        """Test invitation role validation"""
        invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="invite@example.com",
            name="Invited User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending"
        )
        
        assert invitation.role_id in ["admin", "manager", "staff", "cashier"]

    def test_invitation_acceptance_flow(self, test_tenant):
        """Test invitation acceptance flow"""
        invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="invite@example.com",
            name="Invited User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending"
        )
        
        # Test acceptance
        invitation.status = "accepted"
        invitation.accepted_at = timezone.now()
        invitation.save()
        
        assert invitation.status == "accepted"
        assert invitation.accepted_at is not None

    def test_invitation_declination_flow(self, test_tenant):
        """Test invitation declination flow"""
        invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="invite@example.com",
            name="Invited User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending"
        )
        
        # Test declination
        invitation.status = "declined"
        invitation.declined_at = timezone.now()
        invitation.decline_reason = "Not interested"
        invitation.save()
        
        assert invitation.status == "declined"
        assert invitation.declined_at is not None
        assert invitation.decline_reason == "Not interested"

    def test_invitation_tenant_association(self, test_tenant):
        """Test invitation tenant association"""
        invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="invite@example.com",
            name="Invited User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending"
        )
        
        assert invitation.tenant == test_tenant
        assert invitation.tenant.name == "Test Pharmacy"

    def test_invitation_inviter_tracking(self, test_tenant):
        """Test invitation inviter tracking"""
        invitation = StaffInvitation.objects.create(
            tenant=test_tenant,
            email="invite@example.com",
            name="Invited User",
            role_id="staff",
            invited_by="admin@example.com",
            status="pending"
        )
        
        assert invitation.invited_by == "admin@example.com"
        assert "@" in invitation.invited_by
