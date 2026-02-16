import pytest
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from core.models import Tenant
from users.models import User

UserModel = get_user_model()

@pytest.mark.django_db
def test_admin_can_create_user():
    tenant = Tenant.objects.create(name="UserTest", schema_name="usertest")
    admin_user = UserModel.objects.create(tenant=tenant, email="admin@usertest.com", name="Admin", role_id="admin", is_active=True)
    client = APIClient()
    client.force_authenticate(user=admin_user)
    response = client.post('/api/v1/users/', {
        "email": "staff@usertest.com",
        "name": "Staff",
        "role": "staff"
    }, format='json')
    assert response.status_code == 201
    assert User.objects.filter(email="staff@usertest.com").exists()

@pytest.mark.django_db
def test_staff_cannot_create_user():
    tenant = Tenant.objects.create(name="UserTest2", schema_name="usertest2")
    staff_user = UserModel.objects.create(tenant=tenant, email="staff@usertest2.com", name="Staff", role_id="staff", is_active=True)
    client = APIClient()
    client.force_authenticate(user=staff_user)
    response = client.post('/api/v1/users/', {
        "email": "unauth@usertest2.com",
        "name": "Should Fail",
        "role": "staff"
    }, format='json')
    assert response.status_code == 403

@pytest.mark.django_db
def test_invite_user_flow():
    tenant = Tenant.objects.create(name="InviteTest", schema_name="invitetest")
    admin_user = UserModel.objects.create(tenant=tenant, email="admin@invitetest.com", name="Admin", role_id="admin", is_active=True)
    client = APIClient()
    client.force_authenticate(user=admin_user)
    invite_data = {
        "email": "invitee@invitetest.com",
        "name": "Invitee",
        "role": "staff",
        "store_ids": [],
        "message": "Welcome!"
    }
    response = client.post('/api/v1/invitations/', invite_data, format='json')
    assert response.status_code == 201
    assert response.data['email'] == "invitee@invitetest.com"
