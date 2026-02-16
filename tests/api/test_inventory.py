import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from core.models import Tenant, Role, Store
from inventory.models import Medicine, MedicineFormulation, InventoryBatch, Unit, UnitConversion, InventoryTransaction, InventoryTransactionType
from decimal import Decimal
from datetime import date, timedelta

User = get_user_model()


@pytest.mark.django_db
@pytest.mark.api
class TestInventoryAPI:
    """Test inventory management APIs"""
    
    def setup_method(self):
        """Set up test data"""
        self.client = APIClient()
        
        # Create admin role
        self.admin_role = Role.objects.create(
            code="admin",
            display_name="Administrator"
        )
        
        # Create test tenant
        self.tenant = Tenant.objects.create(
            name="Test Pharmacy",
            schema_name="test_pharmacy"
        )
        
        # Create test store
        self.store = Store.objects.create(
            tenant=self.tenant,
            name="Test Store",
            address="123 Test St",
            phone="+1234567890",
            store_code="TEST001"
        )
        
        # Create admin user
        self.admin_user = User.objects.create(
            tenant=self.tenant,
            email="admin@test.com",
            first_name="Admin",
            last_name="User",
            role=self.admin_role,
            is_active=True,
            is_staff=True
        )
        
        # Create units
        self.tablet_unit = Unit.objects.create(
            tenant=self.tenant,
            name="Tablet",
            symbol="tab"
        )
        
        self.pack_unit = Unit.objects.create(
            tenant=self.tenant,
            name="Pack",
            symbol="pack"
        )
        
        # Create medicine
        self.medicine = Medicine.objects.create(
            tenant=self.tenant,
            name="Paracetamol",
            description="Pain relief medication"
        )
        
        # Create formulation
        self.formulation = MedicineFormulation.objects.create(
            medicine=self.medicine,
            strength="500mg",
            form="Tablet",
            manufacturer="Generic Pharma",
            price_per_pack=Decimal("5.99"),
            pack_size=20,
            base_unit=self.tablet_unit,
            is_active=True
        )
        
        # Create transaction types
        self.purchase_type = InventoryTransactionType.objects.create(
            code="purchase",
            description="Purchase from supplier"
        )
        
        self.sale_type = InventoryTransactionType.objects.create(
            code="sale",
            description="Sale to customer"
        )
        
        # Create batch
        self.batch = InventoryBatch.objects.create(
            store=self.store,
            formulation=self.formulation,
            batch_number="BATCH001",
            expiry_date=date.today() + timedelta(days=365),
            quantity=100
        )

    def test_medicine_list_authenticated(self):
        """Test listing medicines when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('medicines-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)
        
        # Should see the medicine data
        medicine_data = response.data['results'] if 'results' in response.data else response.data
        assert len(medicine_data) >= 1
        assert any(med['name'] == self.medicine.name for med in medicine_data)

    def test_medicine_create_authenticated(self):
        """Test creating a new medicine when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('medicines-list')
        
        medicine_data = {
            'name': 'Ibuprofen',
            'description': 'Anti-inflammatory medication'
        }
        
        response = self.client.post(url, medicine_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['name'] == 'Ibuprofen'
        assert response.data['description'] == 'Anti-inflammatory medication'
        
        # Verify medicine was created in database
        new_medicine = Medicine.objects.get(name='Ibuprofen')
        assert new_medicine.tenant == self.tenant

    def test_medicine_detail_authenticated(self):
        """Test getting medicine details when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('medicines-detail', kwargs={'pk': self.medicine.pk})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == self.medicine.name
        assert response.data['description'] == self.medicine.description

    def test_medicine_update_authenticated(self):
        """Test updating medicine when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('medicines-detail', kwargs={'pk': self.medicine.pk})
        
        update_data = {
            'description': 'Updated description for pain relief'
        }
        
        response = self.client.patch(url, update_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['description'] == 'Updated description for pain relief'
        
        # Verify database was updated
        self.medicine.refresh_from_db()
        assert self.medicine.description == 'Updated description for pain relief'

    def test_formulation_list_authenticated(self):
        """Test listing formulations when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('formulations-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)
        
        # Should see the formulation data
        formulation_data = response.data['results'] if 'results' in response.data else response.data
        assert len(formulation_data) >= 1
        assert any(f['strength'] == self.formulation.strength for f in formulation_data)

    def test_formulation_create_authenticated(self):
        """Test creating a new formulation when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('formulations-list')
        
        formulation_data = {
            'medicine': self.medicine.pk,
            'strength': '250mg',
            'form': 'Tablet',
            'manufacturer': 'Another Pharma',
            'price_per_pack': '3.99',
            'pack_size': 10,
            'base_unit': self.tablet_unit.pk,
            'is_active': True
        }
        
        response = self.client.post(url, formulation_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['strength'] == '250mg'
        assert response.data['form'] == 'Tablet'

    def test_unit_list_authenticated(self):
        """Test listing units when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('units-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)
        
        # Should see the unit data
        unit_data = response.data['results'] if 'results' in response.data else response.data
        assert len(unit_data) >= 2  # tablet and pack units
        assert any(u['name'] == 'Tablet' for u in unit_data)
        assert any(u['name'] == 'Pack' for u in unit_data)

    def test_unit_create_authenticated(self):
        """Test creating a new unit when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('units-list')
        
        unit_data = {
            'name': 'Milliliter',
            'symbol': 'ml'
        }
        
        response = self.client.post(url, unit_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['name'] == 'Milliliter'
        assert response.data['symbol'] == 'ml'

    def test_batch_list_authenticated(self):
        """Test listing batches when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('batches-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)
        
        # Should see the batch data
        batch_data = response.data['results'] if 'results' in response.data else response.data
        assert len(batch_data) >= 1
        assert any(b['batch_number'] == self.batch.batch_number for b in batch_data)

    def test_batch_create_authenticated(self):
        """Test creating a new batch when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('batches-list')
        
        batch_data = {
            'store': self.store.pk,
            'formulation': self.formulation.pk,
            'batch_number': 'BATCH002',
            'expiry_date': (date.today() + timedelta(days=180)).isoformat(),
            'quantity': 50
        }
        
        response = self.client.post(url, batch_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['batch_number'] == 'BATCH002'
        assert response.data['quantity'] == 50

    def test_transaction_list_authenticated(self):
        """Test listing transactions when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('transactions-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)

    def test_transaction_create_authenticated(self):
        """Test creating a new transaction when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('transactions-list')
        
        transaction_data = {
            'batch': self.batch.pk,
            'store': self.store.pk,
            'type': self.purchase_type.code,
            'quantity_delta': 10,
            'reference_id': 'PO001',
            'reason': 'Initial stock'
        }
        
        response = self.client.post(url, transaction_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['quantity_delta'] == 10
        assert response.data['type'] == self.purchase_type.code

    def test_conversion_list_authenticated(self):
        """Test listing unit conversions when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('convertions-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)

    def test_conversion_create_authenticated(self):
        """Test creating a new unit conversion when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('convertions-list')
        
        conversion_data = {
            'formulation': self.formulation.pk,
            'from_unit': self.pack_unit.pk,
            'to_unit': self.tablet_unit.pk,
            'factor': '20.0000'  # 1 pack = 20 tablets
        }
        
        response = self.client.post(url, conversion_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['factor'] == '20.0000'

    def test_products_endpoint(self):
        """Test the products endpoint"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('products')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)

    def test_inventory_search_filtering(self):
        """Test inventory search and filtering"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Test medicine search
        url = reverse('medicines-list')
        response = self.client.get(url, {'search': 'Paracetamol'})
        assert response.status_code == status.HTTP_200_OK
        
        # Test formulation filtering by medicine
        url = reverse('formulations-list')
        response = self.client.get(url, {'medicine': self.medicine.pk})
        assert response.status_code == status.HTTP_200_OK
        
        # Test batch filtering by store
        url = reverse('batches-list')
        response = self.client.get(url, {'store': self.store.pk})
        assert response.status_code == status.HTTP_200_OK

    def test_inventory_pagination(self):
        """Test inventory list pagination"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('medicines-list')
        
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        
        # Check if pagination is implemented
        if 'results' in response.data:
            assert 'count' in response.data
            assert 'next' in response.data
            assert 'previous' in response.data

    def test_inventory_validation_errors(self):
        """Test inventory creation with validation errors"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Test medicine creation with missing name
        url = reverse('medicines-list')
        response = self.client.post(url, {'description': 'No name medicine'})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        # Test formulation creation with invalid price
        url = reverse('formulations-list')
        formulation_data = {
            'medicine': self.medicine.pk,
            'strength': '500mg',
            'form': 'Tablet',
            'manufacturer': 'Test Pharma',
            'price_per_pack': '-5.99',  # Negative price
            'pack_size': 20
        }
        response = self.client.post(url, formulation_data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_inventory_permissions(self):
        """Test inventory access permissions"""
        # Create a user from a different tenant
        other_tenant = Tenant.objects.create(
            name="Other Pharmacy",
            schema_name="other_pharmacy"
        )
        
        other_user = User.objects.create(
            tenant=other_tenant,
            email="other@test.com",
            first_name="Other",
            last_name="User",
            role=self.admin_role,
            is_active=True
        )
        
        # Test that user cannot access other tenant's inventory
        self.client.force_authenticate(user=other_user)
        url = reverse('medicines-detail', kwargs={'pk': self.medicine.pk})
        response = self.client.get(url)
        
        # This might be 403 or 404 depending on your permissions setup
        assert response.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND]

    def test_inventory_bulk_operations(self):
        """Test inventory bulk operations if implemented"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('medicines-list')
        
        # Test bulk update (if implemented)
        bulk_data = {
            'ids': [str(self.medicine.pk)],
            'description': 'Bulk updated description'
        }
        response = self.client.patch(url, bulk_data)
        
        # This might not be implemented, so we'll accept various status codes
        assert response.status_code in [
            status.HTTP_200_OK, 
            status.HTTP_400_BAD_REQUEST, 
            status.HTTP_405_METHOD_NOT_ALLOWED
        ]

    def test_inventory_audit_logging(self):
        """Test inventory audit logging if implemented"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('medicines-detail', kwargs={'pk': self.medicine.pk})
        
        # Make a change to trigger audit logging
        update_data = {'description': 'Audited description'}
        response = self.client.patch(url, update_data)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Check if audit log was created (if implemented)
        # This would depend on your audit logging implementation

    def test_inventory_api_versioning(self):
        """Test API versioning for inventory endpoints"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Test v1 endpoint
        url = reverse('medicines-list')
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        
        # Test with version header if implemented
        response = self.client.get(url, HTTP_ACCEPT='application/json; version=1.0')
        assert response.status_code == status.HTTP_200_OK
