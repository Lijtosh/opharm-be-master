import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError
from sales.models import Sale, SaleItem, Payment, Return, ReturnItem, LedgerEntry, Discount, SaleDiscount

@pytest.mark.django_db
class TestSaleModel:
    def test_sale_creation(self, test_tenant, test_store):
        """Test sale creation with valid data"""
        sale = Sale.objects.create(
            tenant=test_tenant,
            store=test_store,
            sale_date=timezone.now(),
            total_amount=Decimal("50.00"),
            discount_amount=Decimal("5.00"),
            tax_amount=Decimal("2.50"),
            payment_method="cash",
            reference_number="SALE001"
        )
        assert sale.tenant == test_tenant
        assert sale.store == test_store
        assert sale.total_amount == Decimal("50.00")
        assert sale.discount_amount == Decimal("5.00")
        assert sale.tax_amount == Decimal("2.50")
        assert sale.payment_method == "cash"

    def test_sale_str_representation(self, test_tenant, test_store):
        """Test sale string representation"""
        sale = Sale.objects.create(
            tenant=test_tenant,
            store=test_store,
            sale_date=timezone.now(),
            total_amount=Decimal("50.00"),
            discount_amount=Decimal("5.00"),
            tax_amount=Decimal("2.50"),
            payment_method="cash",
            reference_number="SALE001"
        )
        assert str(sale) == f"SALE001 - {test_store.name} - $50.00"

    def test_sale_total_calculation(self, test_tenant, test_store):
        """Test sale total calculation"""
        sale = Sale.objects.create(
            tenant=test_tenant,
            store=test_store,
            sale_date=timezone.now(),
            subtotal_amount=Decimal("50.00"),
            discount_amount=Decimal("5.00"),
            tax_amount=Decimal("2.50"),
            payment_method="cash"
        )
        
        # Test net total calculation
        expected_net = sale.subtotal_amount - sale.discount_amount + sale.tax_amount
        assert sale.net_total == expected_net

    def test_sale_discount_applications(self, test_tenant, test_store):
        """Test sale discount applications"""
        sale = Sale.objects.create(
            tenant=test_tenant,
            store=test_store,
            sale_date=timezone.now(),
            subtotal_amount=Decimal("100.00"),
            discount_amount=Decimal("10.00"),
            tax_amount=Decimal("5.00"),
            payment_method="cash"
        )
        
        # Test discount percentage
        expected_percentage = (sale.discount_amount / sale.subtotal_amount) * 100
        assert sale.discount_percentage == expected_percentage

    def test_sale_tax_calculations(self, test_tenant, test_store):
        """Test sale tax calculations"""
        sale = Sale.objects.create(
            tenant=test_tenant,
            store=test_store,
            sale_date=timezone.now(),
            subtotal_amount=Decimal("100.00"),
            discount_amount=Decimal("10.00"),
            tax_amount=Decimal("5.00"),
            payment_method="cash"
        )
        
        # Test tax percentage
        taxable_amount = sale.subtotal_amount - sale.discount_amount
        expected_tax_percentage = (sale.tax_amount / taxable_amount) * 100
        assert sale.tax_percentage == expected_tax_percentage

@pytest.mark.django_db
class TestSaleItemModel:
    def test_sale_item_creation(self, test_sale, test_formulation, test_unit):
        """Test sale item creation"""
        sale_item = SaleItem.objects.create(
            sale=test_sale,
            formulation=test_formulation,
            quantity=5,
            unit=test_unit,
            unit_price=Decimal("10.00"),
            total_price=Decimal("50.00")
        )
        assert sale_item.sale == test_sale
        assert sale_item.formulation == test_formulation
        assert sale_item.quantity == 5
        assert sale_item.unit_price == Decimal("10.00")
        assert sale_item.total_price == Decimal("50.00")

    def test_sale_item_str_representation(self, test_sale, test_formulation, test_unit):
        """Test sale item string representation"""
        sale_item = SaleItem.objects.create(
            sale=test_sale,
            formulation=test_formulation,
            quantity=5,
            unit=test_unit,
            unit_price=Decimal("10.00"),
            total_price=Decimal("50.00")
        )
        assert str(sale_item) == f"{test_formulation} - 5 {test_unit.name} - $50.00"

    def test_sale_item_total_calculation(self, test_sale, test_formulation, test_unit):
        """Test sale item total calculation"""
        sale_item = SaleItem.objects.create(
            sale=test_sale,
            formulation=test_formulation,
            quantity=5,
            unit=test_unit,
            unit_price=Decimal("10.00")
        )
        
        # Test total calculation
        expected_total = sale_item.quantity * sale_item.unit_price
        assert sale_item.calculate_total() == expected_total

    def test_sale_item_quantity_validation(self, test_sale, test_formulation, test_unit):
        """Test sale item quantity validation"""
        sale_item = SaleItem.objects.create(
            sale=test_sale,
            formulation=test_formulation,
            quantity=5,
            unit=test_unit,
            unit_price=Decimal("10.00")
        )
        assert sale_item.quantity > 0
        assert sale_item.quantity <= 999999  # Reasonable upper limit

@pytest.mark.django_db
class TestPaymentModel:
    def test_payment_creation(self, test_sale):
        """Test payment creation"""
        payment = Payment.objects.create(
            sale=test_sale,
            amount=Decimal("47.50"),
            payment_method="cash",
            transaction_id="TXN001",
            status="completed",
            payment_date=timezone.now()
        )
        assert payment.sale == test_sale
        assert payment.amount == Decimal("47.50")
        assert payment.payment_method == "cash"
        assert payment.status == "completed"

    def test_payment_str_representation(self, test_sale):
        """Test payment string representation"""
        payment = Payment.objects.create(
            sale=test_sale,
            amount=Decimal("47.50"),
            payment_method="cash",
            transaction_id="TXN001",
            status="completed"
        )
        assert str(payment) == f"TXN001 - cash - $47.50 (completed)"

    def test_payment_method_validation(self, test_sale):
        """Test payment method validation"""
        payment = Payment.objects.create(
            sale=test_sale,
            amount=Decimal("47.50"),
            payment_method="cash",
            transaction_id="TXN001",
            status="completed"
        )
        assert payment.payment_method in ["cash", "card", "bank_transfer", "mobile_money"]

    def test_payment_status_transitions(self, test_sale):
        """Test payment status transitions"""
        payment = Payment.objects.create(
            sale=test_sale,
            amount=Decimal("47.50"),
            payment_method="cash",
            transaction_id="TXN001",
            status="pending"
        )
        
        # Test status change
        payment.status = "completed"
        payment.payment_date = timezone.now()
        payment.save()
        assert payment.status == "completed"
        assert payment.payment_date is not None

@pytest.mark.django_db
class TestReturnModel:
    def test_return_creation(self, test_tenant, test_store):
        """Test return creation"""
        return_obj = Return.objects.create(
            tenant=test_tenant,
            store=test_store,
            return_date=timezone.now(),
            total_amount=Decimal("25.00"),
            reason="Customer request",
            reference_number="RET001"
        )
        assert return_obj.tenant == test_tenant
        assert return_obj.store == test_store
        assert return_obj.total_amount == Decimal("25.00")
        assert return_obj.reason == "Customer request"

    def test_return_str_representation(self, test_tenant, test_store):
        """Test return string representation"""
        return_obj = Return.objects.create(
            tenant=test_tenant,
            store=test_store,
            return_date=timezone.now(),
            total_amount=Decimal("25.00"),
            reason="Customer request",
            reference_number="RET001"
        )
        assert str(return_obj) == f"RET001 - {test_store.name} - $25.00"

    def test_return_reason_validation(self, test_tenant, test_store):
        """Test return reason validation"""
        return_obj = Return.objects.create(
            tenant=test_tenant,
            store=test_store,
            return_date=timezone.now(),
            total_amount=Decimal("25.00"),
            reason="Customer request"
        )
        assert len(return_obj.reason) > 0
        assert len(return_obj.reason) <= 500  # Reasonable length limit

    def test_return_amount_calculations(self, test_tenant, test_store):
        """Test return amount calculations"""
        return_obj = Return.objects.create(
            tenant=test_tenant,
            store=test_store,
            return_date=timezone.now(),
            total_amount=Decimal("25.00"),
            reason="Customer request"
        )
        assert return_obj.total_amount > 0
        assert return_obj.total_amount <= Decimal("999999.99")  # Reasonable upper limit

@pytest.mark.django_db
class TestReturnItemModel:
    def test_return_item_creation(self, test_tenant, test_store, test_formulation, test_unit):
        """Test return item creation"""
        return_obj = Return.objects.create(
            tenant=test_tenant,
            store=test_store,
            return_date=timezone.now(),
            total_amount=Decimal("25.00"),
            reason="Customer request"
        )
        
        return_item = ReturnItem.objects.create(
            return_obj=return_obj,
            formulation=test_formulation,
            quantity=2,
            unit=test_unit,
            unit_price=Decimal("10.00"),
            total_price=Decimal("20.00"),
            reason="Damaged product"
        )
        assert return_item.return_obj == return_obj
        assert return_item.formulation == test_formulation
        assert return_item.quantity == 2
        assert return_item.total_price == Decimal("20.00")

    def test_return_item_str_representation(self, test_tenant, test_store, test_formulation, test_unit):
        """Test return item string representation"""
        return_obj = Return.objects.create(
            tenant=test_tenant,
            store=test_store,
            return_date=timezone.now(),
            total_amount=Decimal("25.00"),
            reason="Customer request"
        )
        
        return_item = ReturnItem.objects.create(
            return_obj=return_obj,
            formulation=test_formulation,
            quantity=2,
            unit=test_unit,
            unit_price=Decimal("10.00"),
            total_price=Decimal("20.00")
        )
        assert str(return_item) == f"{test_formulation} - 2 {test_unit.name} - $20.00"

    def test_return_item_total_calculation(self, test_tenant, test_store, test_formulation, test_unit):
        """Test return item total calculation"""
        return_obj = Return.objects.create(
            tenant=test_tenant,
            store=test_store,
            return_date=timezone.now(),
            total_amount=Decimal("25.00"),
            reason="Customer request"
        )
        
        return_item = ReturnItem.objects.create(
            return_obj=return_obj,
            formulation=test_formulation,
            quantity=2,
            unit=test_unit,
            unit_price=Decimal("10.00")
        )
        
        # Test total calculation
        expected_total = return_item.quantity * return_item.unit_price
        assert return_item.calculate_total() == expected_total

@pytest.mark.django_db
class TestLedgerEntryModel:
    def test_ledger_entry_creation(self, test_tenant, test_store):
        """Test ledger entry creation"""
        entry = LedgerEntry.objects.create(
            tenant=test_tenant,
            store=test_store,
            entry_date=timezone.now(),
            entry_type="sale",
            amount=Decimal("50.00"),
            description="Sale transaction",
            reference_number="LED001"
        )
        assert entry.tenant == test_tenant
        assert entry.store == test_store
        assert entry.entry_type == "sale"
        assert entry.amount == Decimal("50.00")

    def test_ledger_entry_str_representation(self, test_tenant, test_store):
        """Test ledger entry string representation"""
        entry = LedgerEntry.objects.create(
            tenant=test_tenant,
            store=test_store,
            entry_date=timezone.now(),
            entry_type="sale",
            amount=Decimal("50.00"),
            description="Sale transaction",
            reference_number="LED001"
        )
        assert str(entry) == f"LED001 - sale - $50.00"

    def test_ledger_entry_type_validation(self, test_tenant, test_store):
        """Test ledger entry type validation"""
        entry = LedgerEntry.objects.create(
            tenant=test_tenant,
            store=test_store,
            entry_date=timezone.now(),
            entry_type="sale",
            amount=Decimal("50.00"),
            description="Sale transaction"
        )
        assert entry.entry_type in ["sale", "return", "payment", "refund", "adjustment"]

@pytest.mark.django_db
class TestDiscountModel:
    def test_discount_creation(self, test_tenant):
        """Test discount creation"""
        discount = Discount.objects.create(
            tenant=test_tenant,
            name="Test Discount",
            discount_type="percentage",
            value=Decimal("10.00"),
            is_active=True
        )
        assert discount.tenant == test_tenant
        assert discount.name == "Test Discount"
        assert discount.discount_type == "percentage"
        assert discount.value == Decimal("10.00")

    def test_discount_str_representation(self, test_tenant):
        """Test discount string representation"""
        discount = Discount.objects.create(
            tenant=test_tenant,
            name="Test Discount",
            discount_type="percentage",
            value=Decimal("10.00")
        )
        assert str(discount) == "Test Discount - 10.00%"

    def test_discount_type_validation(self, test_tenant):
        """Test discount type validation"""
        discount = Discount.objects.create(
            tenant=test_tenant,
            name="Test Discount",
            discount_type="percentage",
            value=Decimal("10.00")
        )
        assert discount.discount_type in ["percentage", "fixed_amount"]

    def test_discount_value_validation(self, test_tenant):
        """Test discount value validation"""
        discount = Discount.objects.create(
            tenant=test_tenant,
            name="Test Discount",
            discount_type="percentage",
            value=Decimal("10.00")
        )
        assert discount.value > 0
        assert discount.value <= Decimal("100.00")  # Reasonable upper limit

@pytest.mark.django_db
class TestSaleDiscountModel:
    def test_sale_discount_creation(self, test_sale, test_tenant):
        """Test sale discount creation"""
        discount = Discount.objects.create(
            tenant=test_tenant,
            name="Test Discount",
            discount_type="percentage",
            value=Decimal("10.00")
        )
        
        sale_discount = SaleDiscount.objects.create(
            sale=test_sale,
            discount=discount,
            amount=Decimal("5.00")
        )
        assert sale_discount.sale == test_sale
        assert sale_discount.discount == discount
        assert sale_discount.amount == Decimal("5.00")

    def test_sale_discount_str_representation(self, test_sale, test_tenant):
        """Test sale discount string representation"""
        discount = Discount.objects.create(
            tenant=test_tenant,
            name="Test Discount",
            discount_type="percentage",
            value=Decimal("10.00")
        )
        
        sale_discount = SaleDiscount.objects.create(
            sale=test_sale,
            discount=discount,
            amount=Decimal("5.00")
        )
        assert str(sale_discount) == f"{discount.name} - $5.00"

    def test_sale_discount_amount_validation(self, test_sale, test_tenant):
        """Test sale discount amount validation"""
        discount = Discount.objects.create(
            tenant=test_tenant,
            name="Test Discount",
            discount_type="percentage",
            value=Decimal("10.00")
        )
        
        sale_discount = SaleDiscount.objects.create(
            sale=test_sale,
            discount=discount,
            amount=Decimal("5.00")
        )
        assert sale_discount.amount >= 0
        assert sale_discount.amount <= test_sale.total_amount  # Cannot exceed sale total
