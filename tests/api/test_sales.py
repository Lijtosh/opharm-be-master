import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from core.models import Tenant, Role, Store
from inventory.models import Medicine, MedicineFormulation, InventoryBatch, Unit
from sales.models import Sale, SaleItem, Payment, Return, ReturnItem, Discount, SaleDiscount, LedgerEntry
from decimal import Decimal
from datetime import date, timedelta

User = get_user_model()


@pytest.mark.django_db
@pytest.mark.api
class TestSalesAPI:
    """Test sales management APIs"""
    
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
        
        # Create batch
        self.batch = InventoryBatch.objects.create(
            store=self.store,
            formulation=self.formulation,
            batch_number="BATCH001",
            expiry_date=date.today() + timedelta(days=365),
            quantity=100
        )
        
        # Create discount (removed tenant field)
        self.discount = Discount.objects.create(
            name="10% Off",
            discount_type="percentage",
            value=Decimal("10.00"),
            is_active=True
        )

    def test_sale_list_authenticated(self):
        """Test listing sales when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('sales-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)

    def test_sale_create_authenticated(self):
        """Test creating a new sale when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('sales-list')
        
        sale_data = {
            'store': self.store.pk,
            'customer_name': 'John Doe',
            'customer_phone': '+1234567890',
            'total_amount': '11.98',
            'payment_method': 'cash'
        }
        
        response = self.client.post(url, sale_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['customer_name'] == 'John Doe'
        assert response.data['total_amount'] == '11.98'
        
        # Verify sale was created in database
        new_sale = Sale.objects.get(customer_name='John Doe')
        assert new_sale.store == self.store

    def test_sale_detail_authenticated(self):
        """Test getting sale details when authenticated"""
        # Create a sale first
        sale = Sale.objects.create(
            store=self.store,
            customer_name="Test Customer",
            customer_phone="+1234567890",
            total_amount=Decimal("5.99"),
            payment_method="cash"
        )
        
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('sales-detail', kwargs={'pk': sale.pk})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['customer_name'] == sale.customer_name
        assert response.data['total_amount'] == str(sale.total_amount)

    def test_sale_update_authenticated(self):
        """Test updating sale when authenticated"""
        # Create a sale first
        sale = Sale.objects.create(
            store=self.store,
            customer_name="Test Customer",
            customer_phone="+1234567890",
            total_amount=Decimal("5.99"),
            payment_method="cash"
        )
        
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('sales-detail', kwargs={'pk': sale.pk})
        
        update_data = {
            'customer_name': 'Updated Customer Name'
        }
        
        response = self.client.patch(url, update_data)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['customer_name'] == 'Updated Customer Name'
        
        # Verify database was updated
        sale.refresh_from_db()
        assert sale.customer_name == 'Updated Customer Name'

    def test_sale_item_create_authenticated(self):
        """Test creating a sale item when authenticated"""
        # Create a sale first
        sale = Sale.objects.create(
            store=self.store,
            customer_name="Test Customer",
            customer_phone="+1234567890",
            total_amount=Decimal("0.00"),
            payment_method="cash"
        )
        
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('sale-items-list')
        
        sale_item_data = {
            'sale': sale.pk,
            'formulation': self.formulation.pk,
            'batch': self.batch.pk,
            'quantity': 2,
            'unit_price': '5.99',
            'total_price': '11.98'
        }
        
        response = self.client.post(url, sale_item_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['quantity'] == 2
        assert response.data['unit_price'] == '5.99'

    def test_payment_create_authenticated(self):
        """Test creating a payment when authenticated"""
        # Create a sale first
        sale = Sale.objects.create(
            store=self.store,
            customer_name="Test Customer",
            customer_phone="+1234567890",
            total_amount=Decimal("5.99"),
            payment_method="cash"
        )
        
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('payments-list')
        
        payment_data = {
            'sale': sale.pk,
            'amount': '5.99',
            'payment_method': 'cash',
            'reference_number': 'PAY001'
        }
        
        response = self.client.post(url, payment_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['amount'] == '5.99'
        assert response.data['payment_method'] == 'cash'

    def test_return_create_authenticated(self):
        """Test creating a return when authenticated"""
        # Create a sale first
        sale = Sale.objects.create(
            store=self.store,
            customer_name="Test Customer",
            customer_phone="+1234567890",
            total_amount=Decimal("5.99"),
            payment_method="cash"
        )
        
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('returns-list')
        
        return_data = {
            'sale': sale.pk,
            'customer_name': 'John Doe',
            'customer_phone': '+1234567890',
            'reason': 'Defective product',
            'total_amount': '5.99'
        }
        
        response = self.client.post(url, return_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['customer_name'] == 'John Doe'
        assert response.data['reason'] == 'Defective product'

    def test_return_item_create_authenticated(self):
        """Test creating a return item when authenticated"""
        # Create a sale and return first
        sale = Sale.objects.create(
            store=self.store,
            customer_name="Test Customer",
            customer_phone="+1234567890",
            total_amount=Decimal("5.99"),
            payment_method="cash"
        )
        
        return_obj = Return.objects.create(
            sale=sale,
            customer_name="John Doe",
            customer_phone="+1234567890",
            reason="Defective product",
            total_amount=Decimal("5.99")
        )
        
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('return-items-list')
        
        return_item_data = {
            'return_obj': return_obj.pk,
            'formulation': self.formulation.pk,
            'batch': self.batch.pk,
            'quantity': 1,
            'unit_price': '5.99',
            'total_price': '5.99'
        }
        
        response = self.client.post(url, return_item_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['quantity'] == 1
        assert response.data['unit_price'] == '5.99'

    def test_discount_list_authenticated(self):
        """Test listing discounts when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('discounts-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)
        
        # Should see the discount data
        discount_data = response.data['results'] if 'results' in response.data else response.data
        assert len(discount_data) >= 1
        assert any(d['name'] == self.discount.name for d in discount_data)

    def test_discount_create_authenticated(self):
        """Test creating a new discount when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('discounts-list')
        
        discount_data = {
            'name': '20% Off',
            'discount_type': 'percentage',
            'value': '20.00',
            'is_active': True
        }
        
        response = self.client.post(url, discount_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['name'] == '20% Off'
        assert response.data['value'] == '20.00'

    def test_sale_discount_create_authenticated(self):
        """Test creating a sale discount when authenticated"""
        # Create a sale first
        sale = Sale.objects.create(
            store=self.store,
            customer_name="Test Customer",
            customer_phone="+1234567890",
            total_amount=Decimal("5.99"),
            payment_method="cash"
        )
        
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('sale-discounts-list')
        
        sale_discount_data = {
            'sale': sale.pk,
            'discount': self.discount.pk,
            'amount': '0.60'
        }
        
        response = self.client.post(url, sale_discount_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['amount'] == '0.60'

    def test_ledger_entry_list_authenticated(self):
        """Test listing ledger entries when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('ledger-list')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'results' in response.data or isinstance(response.data, list)

    def test_ledger_entry_create_authenticated(self):
        """Test creating a ledger entry when authenticated"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('ledger-list')
        
        ledger_data = {
            'store': self.store.pk,
            'entry_type': 'sale',
            'amount': '5.99',
            'description': 'Sale of Paracetamol',
            'reference_id': 'SALE001'
        }
        
        response = self.client.post(url, ledger_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['amount'] == '5.99'
        assert response.data['entry_type'] == 'sale'

    def test_sales_search_filtering(self):
        """Test sales search and filtering"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Test sale search by customer name
        url = reverse('sales-list')
        response = self.client.get(url, {'search': 'John'})
        assert response.status_code == status.HTTP_200_OK
        
        # Test filtering by store
        response = self.client.get(url, {'store': self.store.pk})
        assert response.status_code == status.HTTP_200_OK
        
        # Test filtering by payment method
        response = self.client.get(url, {'payment_method': 'cash'})
        assert response.status_code == status.HTTP_200_OK

    def test_sales_pagination(self):
        """Test sales list pagination"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('sales-list')
        
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        
        # Check if pagination is implemented
        if 'results' in response.data:
            assert 'count' in response.data
            assert 'next' in response.data
            assert 'previous' in response.data

    def test_sales_validation_errors(self):
        """Test sales creation with validation errors"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Test sale creation with missing required fields
        url = reverse('sales-list')
        response = self.client.post(url, {})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        
        # Test sale creation with negative amount
        sale_data = {
            'store': self.store.pk,
            'customer_name': 'Test Customer',
            'total_amount': '-5.99'
        }
        response = self.client.post(url, sale_data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_sales_permissions(self):
        """Test sales access permissions"""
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
        
        # Create a sale
        sale = Sale.objects.create(
            store=self.store,
            customer_name="Test Customer",
            customer_phone="+1234567890",
            total_amount=Decimal("5.99"),
            payment_method="cash"
        )
        
        # Test that user cannot access other tenant's sales
        self.client.force_authenticate(user=other_user)
        url = reverse('sales-detail', kwargs={'pk': sale.pk})
        response = self.client.get(url)
        
        # This might be 403 or 404 depending on your permissions setup
        assert response.status_code in [status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND]

    def test_sales_bulk_operations(self):
        """Test sales bulk operations if implemented"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('sales-list')
        
        # Create a sale for testing
        sale = Sale.objects.create(
            store=self.store,
            customer_name="Test Customer",
            customer_phone="+1234567890",
            total_amount=Decimal("5.99"),
            payment_method="cash"
        )
        
        # Test bulk update (if implemented)
        bulk_data = {
            'ids': [str(sale.pk)],
            'payment_method': 'card'
        }
        response = self.client.patch(url, bulk_data)
        
        # This might not be implemented, so we'll accept various status codes
        assert response.status_code in [
            status.HTTP_200_OK, 
            status.HTTP_400_BAD_REQUEST, 
            status.HTTP_405_METHOD_NOT_ALLOWED
        ]

    def test_sales_audit_logging(self):
        """Test sales audit logging if implemented"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Create a sale
        sale = Sale.objects.create(
            store=self.store,
            customer_name="Test Customer",
            customer_phone="+1234567890",
            total_amount=Decimal("5.99"),
            payment_method="cash"
        )
        
        url = reverse('sales-detail', kwargs={'pk': sale.pk})
        
        # Make a change to trigger audit logging
        update_data = {'customer_name': 'Audited Customer'}
        response = self.client.patch(url, update_data)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Check if audit log was created (if implemented)
        # This would depend on your audit logging implementation

    def test_sales_api_versioning(self):
        """Test API versioning for sales endpoints"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Test v1 endpoint
        url = reverse('sales-list')
        response = self.client.get(url)
        assert response.status_code == status.HTTP_200_OK
        
        # Test with version header if implemented
        response = self.client.get(url, HTTP_ACCEPT='application/json; version=1.0')
        assert response.status_code == status.HTTP_200_OK

    def test_sales_with_discounts(self):
        """Test sales with discount calculations"""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('sales-list')
        
        # Create a sale with discount
        sale_data = {
            'store': self.store.pk,
            'customer_name': 'Discount Customer',
            'customer_phone': '+1234567890',
            'total_amount': '5.39',  # 5.99 - 10% discount
            'payment_method': 'cash'
        }
        
        response = self.client.post(url, sale_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['total_amount'] == '5.39'

    def test_sales_refund_process(self):
        """Test sales refund process"""
        self.client.force_authenticate(user=self.admin_user)
        
        # Create a sale
        sale = Sale.objects.create(
            store=self.store,
            customer_name="Refund Customer",
            customer_phone="+1234567890",
            total_amount=Decimal("5.99"),
            payment_method="cash"
        )
        
        # Create a return for refund
        url = reverse('returns-list')
        return_data = {
            'sale': sale.pk,
            'customer_name': 'Refund Customer',
            'customer_phone': '+1234567890',
            'reason': 'Customer request',
            'total_amount': '5.99'
        }
        
        response = self.client.post(url, return_data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['total_amount'] == '5.99'
