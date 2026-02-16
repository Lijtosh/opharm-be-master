import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from django.utils import timezone
from django.core.exceptions import ValidationError
from inventory.models import Medicine, MedicineFormulation, InventoryBatch, Unit, UnitConversion, InventoryTransaction, FormulationUnitPrice

@pytest.mark.django_db
class TestMedicineModel:
    def test_medicine_creation(self, test_tenant):
        """Test medicine creation with valid data"""
        medicine = Medicine.objects.create(
            tenant=test_tenant,
            name="Test Medicine",
            generic_name="Test Generic",
            category="tablet",
            description="Test medicine description",
            is_active=True
        )
        assert medicine.name == "Test Medicine"
        assert medicine.generic_name == "Test Generic"
        assert medicine.category == "tablet"
        assert medicine.tenant == test_tenant
        assert medicine.is_active is True

    def test_medicine_str_representation(self, test_tenant):
        """Test medicine string representation"""
        medicine = Medicine.objects.create(
            tenant=test_tenant,
            name="Test Medicine",
            generic_name="Test Generic",
            category="tablet",
            description="Test medicine description"
        )
        assert str(medicine) == "Test Medicine"

    def test_medicine_name_validation(self, test_tenant):
        """Test medicine name validation"""
        medicine = Medicine.objects.create(
            tenant=test_tenant,
            name="Test Medicine",
            generic_name="Test Generic",
            category="tablet"
        )
        assert len(medicine.name) > 0
        assert medicine.name.strip() == medicine.name

    def test_medicine_category_assignment(self, test_tenant):
        """Test medicine category assignment"""
        medicine = Medicine.objects.create(
            tenant=test_tenant,
            name="Test Medicine",
            generic_name="Test Generic",
            category="tablet"
        )
        assert medicine.category in ["tablet", "capsule", "liquid", "injection", "cream"]

@pytest.mark.django_db
class TestMedicineFormulationModel:
    def test_formulation_creation(self, test_medicine):
        """Test formulation creation"""
        formulation = MedicineFormulation.objects.create(
            medicine=test_medicine,
            strength="500mg",
            dosage_form="tablet",
            manufacturer="Test Manufacturer",
            is_active=True
        )
        assert formulation.medicine == test_medicine
        assert formulation.strength == "500mg"
        assert formulation.dosage_form == "tablet"
        assert formulation.manufacturer == "Test Manufacturer"

    def test_formulation_str_representation(self, test_medicine):
        """Test formulation string representation"""
        formulation = MedicineFormulation.objects.create(
            medicine=test_medicine,
            strength="500mg",
            dosage_form="tablet",
            manufacturer="Test Manufacturer"
        )
        assert str(formulation) == f"{test_medicine.name} - 500mg tablet"

    def test_formulation_strength_validation(self, test_medicine):
        """Test formulation strength validation"""
        formulation = MedicineFormulation.objects.create(
            medicine=test_medicine,
            strength="500mg",
            dosage_form="tablet",
            manufacturer="Test Manufacturer"
        )
        assert len(formulation.strength) > 0
        assert "mg" in formulation.strength or "ml" in formulation.strength

    def test_formulation_ingredients(self, test_medicine):
        """Test formulation ingredients"""
        formulation = MedicineFormulation.objects.create(
            medicine=test_medicine,
            strength="500mg",
            dosage_form="tablet",
            manufacturer="Test Manufacturer",
            ingredients=["Active Ingredient", "Excipient 1", "Excipient 2"]
        )
        assert len(formulation.ingredients) == 3
        assert "Active Ingredient" in formulation.ingredients

@pytest.mark.django_db
class TestInventoryBatchModel:
    def test_batch_creation(self, test_formulation, test_unit):
        """Test batch creation"""
        batch = InventoryBatch.objects.create(
            formulation=test_formulation,
            batch_number="BATCH001",
            quantity=100,
            unit=test_unit,
            cost_price=Decimal("1.50"),
            selling_price=Decimal("2.00"),
            expiry_date=timezone.now() + timedelta(days=365),
            manufacturing_date=timezone.now() - timedelta(days=30)
        )
        assert batch.formulation == test_formulation
        assert batch.batch_number == "BATCH001"
        assert batch.quantity == 100
        assert batch.cost_price == Decimal("1.50")

    def test_batch_str_representation(self, test_formulation, test_unit):
        """Test batch string representation"""
        batch = InventoryBatch.objects.create(
            formulation=test_formulation,
            batch_number="BATCH001",
            quantity=100,
            unit=test_unit,
            cost_price=Decimal("1.50"),
            selling_price=Decimal("2.00"),
            expiry_date=timezone.now() + timedelta(days=365),
            manufacturing_date=timezone.now() - timedelta(days=30)
        )
        assert str(batch) == f"{test_formulation} - BATCH001"

    def test_batch_expiry_validation(self, test_formulation, test_unit):
        """Test batch expiry validation"""
        batch = InventoryBatch.objects.create(
            formulation=test_formulation,
            batch_number="BATCH001",
            quantity=100,
            unit=test_unit,
            cost_price=Decimal("1.50"),
            selling_price=Decimal("2.00"),
            expiry_date=timezone.now() + timedelta(days=365),
            manufacturing_date=timezone.now() - timedelta(days=30)
        )
        assert batch.expiry_date > batch.manufacturing_date
        assert batch.expiry_date > timezone.now()

    def test_batch_stock_calculations(self, test_formulation, test_unit):
        """Test batch stock calculations"""
        batch = InventoryBatch.objects.create(
            formulation=test_formulation,
            batch_number="BATCH001",
            quantity=100,
            unit=test_unit,
            cost_price=Decimal("1.50"),
            selling_price=Decimal("2.00"),
            expiry_date=timezone.now() + timedelta(days=365),
            manufacturing_date=timezone.now() - timedelta(days=30)
        )
        
        # Test available stock
        assert batch.available_stock == 100
        
        # Test total value
        expected_value = batch.quantity * batch.cost_price
        assert batch.total_value == expected_value

    def test_batch_cost_calculations(self, test_formulation, test_unit):
        """Test batch cost calculations"""
        batch = InventoryBatch.objects.create(
            formulation=test_formulation,
            batch_number="BATCH001",
            quantity=100,
            unit=test_unit,
            cost_price=Decimal("1.50"),
            selling_price=Decimal("2.00"),
            expiry_date=timezone.now() + timedelta(days=365),
            manufacturing_date=timezone.now() - timedelta(days=30)
        )
        
        # Test profit margin
        expected_margin = batch.selling_price - batch.cost_price
        assert batch.profit_margin == expected_margin
        
        # Test profit percentage
        expected_percentage = (expected_margin / batch.cost_price) * 100
        assert batch.profit_percentage == expected_percentage

@pytest.mark.django_db
class TestUnitModel:
    def test_unit_creation(self):
        """Test unit creation"""
        unit = Unit.objects.create(
            name="tablet",
            short_name="tab",
            description="Tablet unit",
            is_active=True
        )
        assert unit.name == "tablet"
        assert unit.short_name == "tab"
        assert unit.description == "Tablet unit"
        assert unit.is_active is True

    def test_unit_str_representation(self):
        """Test unit string representation"""
        unit = Unit.objects.create(
            name="tablet",
            short_name="tab",
            description="Tablet unit"
        )
        assert str(unit) == "tablet (tab)"

    def test_unit_conversion_calculations(self):
        """Test unit conversion calculations"""
        # Create base unit
        tablet = Unit.objects.create(
            name="tablet",
            short_name="tab",
            description="Tablet unit"
        )
        
        # Create conversion unit
        pack = Unit.objects.create(
            name="pack",
            short_name="pack",
            description="Pack of tablets"
        )
        
        # Create conversion
        conversion = UnitConversion.objects.create(
            from_unit=tablet,
            to_unit=pack,
            conversion_factor=Decimal("10.0")
        )
        
        # Test conversion
        assert conversion.convert(50) == Decimal("5.0")  # 50 tablets = 5 packs

@pytest.mark.django_db
class TestUnitConversionModel:
    def test_conversion_creation(self):
        """Test unit conversion creation"""
        tablet = Unit.objects.create(name="tablet", short_name="tab")
        pack = Unit.objects.create(name="pack", short_name="pack")
        
        conversion = UnitConversion.objects.create(
            from_unit=tablet,
            to_unit=pack,
            conversion_factor=Decimal("10.0"),
            is_active=True
        )
        assert conversion.from_unit == tablet
        assert conversion.to_unit == pack
        assert conversion.conversion_factor == Decimal("10.0")

    def test_conversion_str_representation(self):
        """Test conversion string representation"""
        tablet = Unit.objects.create(name="tablet", short_name="tab")
        pack = Unit.objects.create(name="pack", short_name="pack")
        
        conversion = UnitConversion.objects.create(
            from_unit=tablet,
            to_unit=pack,
            conversion_factor=Decimal("10.0")
        )
        assert str(conversion) == f"1 {tablet.name} = 10.0 {pack.name}"

    def test_conversion_calculations(self):
        """Test conversion calculations"""
        tablet = Unit.objects.create(name="tablet", short_name="tab")
        pack = Unit.objects.create(name="pack", short_name="pack")
        
        conversion = UnitConversion.objects.create(
            from_unit=tablet,
            to_unit=pack,
            conversion_factor=Decimal("10.0")
        )
        
        # Test forward conversion
        result = conversion.convert(50)
        assert result == Decimal("5.0")
        
        # Test reverse conversion
        reverse_result = conversion.convert_reverse(5)
        assert reverse_result == Decimal("50.0")

@pytest.mark.django_db
class TestInventoryTransactionModel:
    def test_transaction_creation(self, test_formulation, test_unit):
        """Test inventory transaction creation"""
        transaction = InventoryTransaction.objects.create(
            formulation=test_formulation,
            transaction_type="purchase",
            quantity=100,
            unit=test_unit,
            unit_price=Decimal("1.50"),
            total_amount=Decimal("150.00"),
            reference_number="TXN001",
            notes="Test transaction"
        )
        assert transaction.formulation == test_formulation
        assert transaction.transaction_type == "purchase"
        assert transaction.quantity == 100
        assert transaction.total_amount == Decimal("150.00")

    def test_transaction_str_representation(self, test_formulation, test_unit):
        """Test transaction string representation"""
        transaction = InventoryTransaction.objects.create(
            formulation=test_formulation,
            transaction_type="purchase",
            quantity=100,
            unit=test_unit,
            unit_price=Decimal("1.50"),
            total_amount=Decimal("150.00"),
            reference_number="TXN001"
        )
        assert str(transaction) == f"{test_formulation} - purchase - 100 {test_unit.name}"

    def test_transaction_type_validation(self, test_formulation, test_unit):
        """Test transaction type validation"""
        transaction = InventoryTransaction.objects.create(
            formulation=test_formulation,
            transaction_type="purchase",
            quantity=100,
            unit=test_unit,
            unit_price=Decimal("1.50"),
            total_amount=Decimal("150.00")
        )
        assert transaction.transaction_type in ["purchase", "sale", "adjustment", "transfer"]

    def test_stock_impact_calculations(self, test_formulation, test_unit):
        """Test stock impact calculations"""
        # Create purchase transaction
        purchase = InventoryTransaction.objects.create(
            formulation=test_formulation,
            transaction_type="purchase",
            quantity=100,
            unit=test_unit,
            unit_price=Decimal("1.50"),
            total_amount=Decimal("150.00")
        )
        
        # Create sale transaction
        sale = InventoryTransaction.objects.create(
            formulation=test_formulation,
            transaction_type="sale",
            quantity=30,
            unit=test_unit,
            unit_price=Decimal("2.00"),
            total_amount=Decimal("60.00")
        )
        
        # Test stock impact
        assert purchase.stock_impact == 100  # Positive for purchase
        assert sale.stock_impact == -30      # Negative for sale

@pytest.mark.django_db
class TestFormulationUnitPriceModel:
    def test_unit_price_creation(self, test_formulation, test_unit):
        """Test formulation unit price creation"""
        unit_price = FormulationUnitPrice.objects.create(
            formulation=test_formulation,
            unit=test_unit,
            price=Decimal("2.00"),
            is_active=True
        )
        assert unit_price.formulation == test_formulation
        assert unit_price.unit == test_unit
        assert unit_price.price == Decimal("2.00")
        assert unit_price.is_active is True

    def test_unit_price_str_representation(self, test_formulation, test_unit):
        """Test unit price string representation"""
        unit_price = FormulationUnitPrice.objects.create(
            formulation=test_formulation,
            unit=test_unit,
            price=Decimal("2.00")
        )
        assert str(unit_price) == f"{test_formulation} - {test_unit.name} - $2.00"

    def test_unit_price_validation(self, test_formulation, test_unit):
        """Test unit price validation"""
        unit_price = FormulationUnitPrice.objects.create(
            formulation=test_formulation,
            unit=test_unit,
            price=Decimal("2.00")
        )
        assert unit_price.price > 0
        assert unit_price.price <= Decimal("999999.99")  # Reasonable upper limit
