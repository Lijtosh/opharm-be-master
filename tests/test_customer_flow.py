import pytest
from rest_framework.test import APIClient
from rest_framework import status
from customers.models import Customer
from orders.models import Order
from core.models import Store, PaymentMethod, Tenant
from users.models import User, UserStore
from inventory.models import MedicineFormulation, Unit
from decimal import Decimal
from django.test import override_settings

@pytest.mark.django_db
class TestCustomerFlow:
    @pytest.fixture(autouse=True)
    def override_settings(self, settings):
        settings.AUTHENTICATION_EXEMPT_ENDPOINTS = ['/api/v1/']
        settings.STORE_CONTEXT_EXEMPT_ENDPOINTS = ['/api/v1/']

    def setup_method(self):
        self.client = APIClient()
        # Setup basic data
        self.tenant = Tenant.objects.create(name="Test Tenant", schema_name="public")
        self.user = User.objects.create_user(email='test@example.com', password='password', username='testuser', tenant=self.tenant)
        self.client.force_authenticate(user=self.user)
        self.store = Store.objects.create(name="Test Store", store_code="TEST001", tenant=self.tenant)
        self.client.defaults['HTTP_X_STORE_CODE'] = self.store.store_code # Add Store Code Header
        UserStore.objects.create(user=self.user, store=self.store)
        self.payment_method = PaymentMethod.objects.create(code='credit', display_name='Credit', is_active=True)
        self.cash_method = PaymentMethod.objects.create(code='cash', display_name='Cash', is_active=True)
        
        # Setup inventory
        from inventory.models import Medicine
        self.unit = Unit.objects.create(name="Tablet", tenant=self.tenant)
        self.medicine = Medicine.objects.create(name="Panadol", tenant=self.tenant)
        self.formulation = MedicineFormulation.objects.create(
            medicine=self.medicine, 
            strength="500mg", 
            form="tablet", 
            manufacturer="GSK",
            price_per_pack=Decimal('10.00'),
            pack_size=10,
            base_unit=self.unit
        )
        # self.formulation.unit_set.add(self.unit) # Not valid M2M

    def test_complete_credit_flow(self):
        # 1. Create Customer
        customer_data = {
            "name": "John Doe",
            "phone": "1234567890",
            "credit_limit": "1000.00"
        }
        response = self.client.post('/api/v1/customers/', customer_data)
        assert response.status_code == status.HTTP_201_CREATED
        customer_id = response.data['id']
        
        # 2. Create Order
        order_data = {
            "customer": customer_id,
            "store": self.store.id,
            "items": [
                {
                    "formulation_id": self.formulation.id,
                    "unit_id": self.unit.id,
                    "quantity": 2,
                    "unit_price": "100.00"
                }
            ],
            "delivery_address": "123 Main St"
        }
        response = self.client.post('/api/v1/orders/', order_data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        order_id = response.data['id']
        assert Decimal(response.data['total_amount']) == Decimal('200.00')
        
        # 3. Reconcile as Credit
        reconcile_data = {
            "payment_method": "credit",
            "amount_tendered": "200.00"
        }
        response = self.client.post(f'/api/v1/orders/{order_id}/reconcile/', reconcile_data)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['payment_status'] == 'CREDIT'
        assert response.data['status'] == 'COMPLETED'
        
        # 4. Verify Customer Balance
        customer = Customer.objects.get(id=customer_id)
        assert customer.outstanding_balance == Decimal('200.00')
        
        # 5. Make Payment (Repayment)
        payment_data = {
            "customer": customer_id,
            "store": self.store.id,
            "amount": "100.00",
            "payment_method": "cash"
        }
        response = self.client.post('/api/v1/customer-payments/', payment_data)
        assert response.status_code == status.HTTP_201_CREATED
        
        # 6. Verify Balance Reduced
        customer.refresh_from_db()
        assert customer.outstanding_balance == Decimal('100.00')

    def test_credit_limit_exceeded(self):
        # Create Customer with low limit
        customer = Customer.objects.create(name="Jane Doe", phone="9876543210", credit_limit=Decimal('100.00'))
        
        # Create Order exceeding limit
        order = Order.objects.create(customer=customer, store=self.store, total_amount=Decimal('200.00'))
        
        # Try to reconcile
        response = self.client.post(f'/api/v1/orders/{order.id}/reconcile/', {"payment_method": "credit"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "Credit limit exceeded" in response.data['error']
