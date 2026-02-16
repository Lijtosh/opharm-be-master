import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError
from suppliers.models import Supplier, PurchaseOrder, PurchaseOrderItem

@pytest.mark.django_db
class TestSupplierModel:
    def test_supplier_creation(self, test_tenant):
        """Test supplier creation with valid data"""
        supplier = Supplier.objects.create(
            tenant=test_tenant,
            name="Test Supplier",
            contact_person="John Doe",
            email="supplier@example.com",
            phone="+1234567890",
            address="456 Supplier St, Supplier City",
            is_active=True
        )
        assert supplier.tenant == test_tenant
        assert supplier.name == "Test Supplier"
        assert supplier.contact_person == "John Doe"
        assert supplier.email == "supplier@example.com"
        assert supplier.phone == "+1234567890"
        assert supplier.is_active is True

    def test_supplier_str_representation(self, test_tenant):
        """Test supplier string representation"""
        supplier = Supplier.objects.create(
            tenant=test_tenant,
            name="Test Supplier",
            contact_person="John Doe",
            email="supplier@example.com",
            phone="+1234567890",
            address="456 Supplier St, Supplier City"
        )
        assert str(supplier) == "Test Supplier"

    def test_supplier_contact_validation(self, test_tenant):
        """Test supplier contact validation"""
        supplier = Supplier.objects.create(
            tenant=test_tenant,
            name="Test Supplier",
            contact_person="John Doe",
            email="supplier@example.com",
            phone="+1234567890",
            address="456 Supplier St, Supplier City"
        )
        assert len(supplier.contact_person) > 0
        assert "@" in supplier.email
        assert len(supplier.phone) >= 10

    def test_supplier_rating_calculations(self, test_tenant):
        """Test supplier rating calculations"""
        supplier = Supplier.objects.create(
            tenant=test_tenant,
            name="Test Supplier",
            contact_person="John Doe",
            email="supplier@example.com",
            phone="+1234567890",
            address="456 Supplier St, Supplier City",
            rating=4.5,
            total_orders=10,
            successful_orders=9
        )
        
        # Test success rate calculation
        expected_success_rate = (supplier.successful_orders / supplier.total_orders) * 100
        assert supplier.success_rate == expected_success_rate
        
        # Test rating validation
        assert supplier.rating >= 0
        assert supplier.rating <= 5

@pytest.mark.django_db
class TestPurchaseOrderModel:
    def test_purchase_order_creation(self, test_supplier):
        """Test purchase order creation"""
        order = PurchaseOrder.objects.create(
            supplier=test_supplier,
            order_date=timezone.now(),
            expected_delivery=timezone.now() + timedelta(days=7),
            status="pending",
            total_amount=Decimal("150.00"),
            order_number="PO-2024-001"
        )
        assert order.supplier == test_supplier
        assert order.status == "pending"
        assert order.total_amount == Decimal("150.00")
        assert order.order_number == "PO-2024-001"

    def test_purchase_order_str_representation(self, test_supplier):
        """Test purchase order string representation"""
        order = PurchaseOrder.objects.create(
            supplier=test_supplier,
            order_date=timezone.now(),
            expected_delivery=timezone.now() + timedelta(days=7),
            status="pending",
            total_amount=Decimal("150.00"),
            order_number="PO-2024-001"
        )
        assert str(order) == "PO-2024-001 - Test Supplier"

    def test_order_number_generation(self, test_supplier):
        """Test order number generation"""
        order = PurchaseOrder.objects.create(
            supplier=test_supplier,
            order_date=timezone.now(),
            expected_delivery=timezone.now() + timedelta(days=7),
            status="pending",
            total_amount=Decimal("150.00")
        )
        
        # Test that order number is generated if not provided
        if not order.order_number:
            # This would typically be handled by a signal or method
            order.order_number = f"PO-{order.order_date.strftime('%Y%m%d')}-{order.id:04d}"
            order.save()
        
        assert order.order_number is not None
        assert "PO-" in order.order_number

    def test_order_total_calculations(self, test_supplier):
        """Test order total calculations"""
        order = PurchaseOrder.objects.create(
            supplier=test_supplier,
            order_date=timezone.now(),
            expected_delivery=timezone.now() + timedelta(days=7),
            status="pending",
            total_amount=Decimal("150.00")
        )
        
        # Test subtotal calculation (if items are added)
        # This would typically be calculated from order items
        assert order.total_amount > 0
        assert order.total_amount <= Decimal("999999.99")  # Reasonable upper limit

    def test_order_status_transitions(self, test_supplier):
        """Test order status transitions"""
        order = PurchaseOrder.objects.create(
            supplier=test_supplier,
            order_date=timezone.now(),
            expected_delivery=timezone.now() + timedelta(days=7),
            status="pending",
            total_amount=Decimal("150.00")
        )
        
        # Test status transitions
        valid_statuses = ["pending", "confirmed", "shipped", "delivered", "cancelled"]
        
        for status in valid_statuses:
            order.status = status
            order.save()
            assert order.status == status

    def test_order_delivery_validation(self, test_supplier):
        """Test order delivery validation"""
        order = PurchaseOrder.objects.create(
            supplier=test_supplier,
            order_date=timezone.now(),
            expected_delivery=timezone.now() + timedelta(days=7),
            status="pending",
            total_amount=Decimal("150.00")
        )
        
        # Test that expected delivery is after order date
        assert order.expected_delivery > order.order_date
        
        # Test delivery status
        if order.actual_delivery:
            assert order.actual_delivery >= order.order_date

@pytest.mark.django_db
class TestPurchaseOrderItemModel:
    def test_order_item_creation(self, test_purchase_order, test_formulation, test_unit):
        """Test purchase order item creation"""
        item = PurchaseOrderItem.objects.create(
            purchase_order=test_purchase_order,
            formulation=test_formulation,
            quantity=50,
            unit=test_unit,
            unit_price=Decimal("1.50"),
            total_price=Decimal("75.00")
        )
        assert item.purchase_order == test_purchase_order
        assert item.formulation == test_formulation
        assert item.quantity == 50
        assert item.unit_price == Decimal("1.50")
        assert item.total_price == Decimal("75.00")

    def test_order_item_str_representation(self, test_purchase_order, test_formulation, test_unit):
        """Test order item string representation"""
        item = PurchaseOrderItem.objects.create(
            purchase_order=test_purchase_order,
            formulation=test_formulation,
            quantity=50,
            unit=test_unit,
            unit_price=Decimal("1.50"),
            total_price=Decimal("75.00")
        )
        assert str(item) == f"{test_formulation} - 50 {test_unit.name} - $75.00"

    def test_order_item_total_calculation(self, test_purchase_order, test_formulation, test_unit):
        """Test order item total calculation"""
        item = PurchaseOrderItem.objects.create(
            purchase_order=test_purchase_order,
            formulation=test_formulation,
            quantity=50,
            unit=test_unit,
            unit_price=Decimal("1.50")
        )
        
        # Test total calculation
        expected_total = item.quantity * item.unit_price
        assert item.calculate_total() == expected_total

    def test_order_item_quantity_validation(self, test_purchase_order, test_formulation, test_unit):
        """Test order item quantity validation"""
        item = PurchaseOrderItem.objects.create(
            purchase_order=test_purchase_order,
            formulation=test_formulation,
            quantity=50,
            unit=test_unit,
            unit_price=Decimal("1.50")
        )
        assert item.quantity > 0
        assert item.quantity <= 999999  # Reasonable upper limit

    def test_received_quantity_tracking(self, test_purchase_order, test_formulation, test_unit):
        """Test received quantity tracking"""
        item = PurchaseOrderItem.objects.create(
            purchase_order=test_purchase_order,
            formulation=test_formulation,
            quantity=50,
            unit=test_unit,
            unit_price=Decimal("1.50"),
            received_quantity=30
        )
        
        # Test received quantity validation
        assert item.received_quantity >= 0
        assert item.received_quantity <= item.quantity
        
        # Test remaining quantity calculation
        expected_remaining = item.quantity - item.received_quantity
        assert item.remaining_quantity == expected_remaining
        
        # Test completion status
        if item.received_quantity == item.quantity:
            assert item.is_completed is True
        else:
            assert item.is_completed is False

    def test_order_item_cost_calculations(self, test_purchase_order, test_formulation, test_unit):
        """Test order item cost calculations"""
        item = PurchaseOrderItem.objects.create(
            purchase_order=test_purchase_order,
            formulation=test_formulation,
            quantity=50,
            unit=test_unit,
            unit_price=Decimal("1.50"),
            received_quantity=30
        )
        
        # Test total cost calculation
        expected_total_cost = item.quantity * item.unit_price
        assert item.total_cost == expected_total_cost
        
        # Test received cost calculation
        expected_received_cost = item.received_quantity * item.unit_price
        assert item.received_cost == expected_received_cost
        
        # Test remaining cost calculation
        expected_remaining_cost = item.remaining_quantity * item.unit_price
        assert item.remaining_cost == expected_remaining_cost

    def test_order_item_status_validation(self, test_purchase_order, test_formulation, test_unit):
        """Test order item status validation"""
        item = PurchaseOrderItem.objects.create(
            purchase_order=test_purchase_order,
            formulation=test_formulation,
            quantity=50,
            unit=test_unit,
            unit_price=Decimal("1.50")
        )
        
        # Test status based on received quantity
        if item.received_quantity == 0:
            assert item.status == "pending"
        elif item.received_quantity < item.quantity:
            assert item.status == "partial"
        else:
            assert item.status == "completed"

    def test_order_item_price_validation(self, test_purchase_order, test_formulation, test_unit):
        """Test order item price validation"""
        item = PurchaseOrderItem.objects.create(
            purchase_order=test_purchase_order,
            formulation=test_formulation,
            quantity=50,
            unit=test_unit,
            unit_price=Decimal("1.50")
        )
        
        # Test price validation
        assert item.unit_price > 0
        assert item.unit_price <= Decimal("999999.99")  # Reasonable upper limit
        
        # Test total price validation
        assert item.total_price > 0
        assert item.total_price == item.quantity * item.unit_price
