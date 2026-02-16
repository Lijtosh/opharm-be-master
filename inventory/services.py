from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from .models import InventoryBatch, InventoryTransaction, UnitConversion
from sales.models import Return, ReturnItem
from django.db import transaction
from django.utils import timezone
from decimal import Decimal
from .models import Medicine, MedicineFormulation, InventoryBatch, Unit, UnitConversion, InventoryTransaction
from core.models import InventoryTransactionType, Store
from users.models import User
import uuid

class InventoryService:
    @staticmethod
    def convert_to_base_units(formulation_id, quantity, from_unit_id):
        try:
            conversion = UnitConversion.objects.get(
                formulation_id=formulation_id,
                from_unit_id=from_unit_id
            )
            return int(quantity * conversion.factor)
        except UnitConversion.DoesNotExist:
            return quantity

    @staticmethod
    def convert_from_base_units(formulation_id, base_quantity, to_unit_id):
        try:
            conversion = UnitConversion.objects.get(
                formulation_id=formulation_id,
                to_unit_id=to_unit_id
            )
            return int(base_quantity / conversion.factor)
        except UnitConversion.DoesNotExist:
            return base_quantity

    @staticmethod
    def check_stock_availability(store_id, formulation_id, required_quantity):
        total_stock = sum(
            batch.quantity for batch in 
            InventoryBatch.objects.filter(
                store_id=store_id,
                formulation_id=formulation_id,
                quantity__gt=0
            )
        )
        return total_stock >= required_quantity

    @staticmethod
    def get_store_stock_summary(store_id, formulation_id=None):
        """Get stock summary for store, optionally filtered by formulation"""
        filters = {'store_id': store_id, 'quantity__gt': 0}
        if formulation_id:
            filters['formulation_id'] = formulation_id
            
        batches = InventoryBatch.objects.filter(**filters).select_related('formulation')
        
        stock_summary = {}
        for batch in batches:
            form_id = str(batch.formulation.id)
            if form_id not in stock_summary:
                stock_summary[form_id] = {
                    'formulation': batch.formulation,
                    'total_quantity': 0,
                    'batches': [],
                    'expiring_soon': []
                }
            
            stock_summary[form_id]['total_quantity'] += batch.quantity
            stock_summary[form_id]['batches'].append(batch)
            
            # Check if expiring within 30 days
            if (batch.expiry_date - timezone.now().date()).days <= 30:
                stock_summary[form_id]['expiring_soon'].append(batch)
        
        return stock_summary

    @staticmethod
    @transaction.atomic
    def deduct_stock(store_id, formulation_id, quantity, reference_id, reason="Sale"):
        """Deduct stock using FEFO (First Expired, First Out) method"""
        # Use same logic as products endpoint - exclude stock expiring within 7 days
        cutoff_date = timezone.now().date() + timezone.timedelta(days=7)
        batches = InventoryBatch.objects.filter(
            store_id=store_id,
            formulation_id=formulation_id,
            quantity__gt=0,
            expiry_date__gt=cutoff_date
        ).order_by('expiry_date', 'created_at')
        
        remaining_quantity = quantity
        deductions = []
        batches_used = []
        
        # Get the SALE transaction type
        sale_type = InventoryTransactionType.objects.get(code='SALE')
        
        for batch in batches:
            if remaining_quantity <= 0:
                break
            
            deduction = min(batch.quantity, remaining_quantity)
            batch.quantity -= deduction
            batch.save()
            
            # Log transaction
            transaction_record = InventoryTransaction.objects.create(
                batch=batch,
                store_id=store_id,
                type=sale_type,
                quantity_delta=-deduction,
                reference_id=reference_id,
                reason=reason
            )
            
            deductions.append({
                'batch': batch,
                'quantity': deduction,
                'transaction': transaction_record
            })
            
            batches_used.append({
                'batch_number': batch.batch_number,
                'quantity_deducted': deduction,
                'remaining_quantity': batch.quantity
            })
            
            remaining_quantity -= deduction
        
        if remaining_quantity > 0:
            # Get formulation details for better error message
            formulation = MedicineFormulation.objects.get(id=formulation_id)
            raise ValueError(f"Insufficient stock for {formulation.medicine.name} {formulation.strength}. Short by {remaining_quantity} base units. Please check stock levels or try a smaller quantity.")
        
        # Get formulation name for response
        formulation = MedicineFormulation.objects.get(id=formulation_id)
        
        # Calculate remaining stock
        remaining_stock = sum(
            batch.quantity for batch in 
            InventoryBatch.objects.filter(
                store_id=store_id,
                formulation_id=formulation_id,
                quantity__gt=0
            )
        )
        
        return {
            'deduction_id': transaction_record.id,
            'formulation_name': f"{formulation.medicine.name} {formulation.strength} {formulation.form}",
            'remaining_stock': remaining_stock,
            'batches_used': batches_used,
            'deductions': deductions
        }

    @staticmethod
    @transaction.atomic
    def add_stock(store_id, formulation_id, quantity, reference_id, reason="Purchase", 
                  batch_number=None, expiry_date=None, purchase_order_item_id=None):
        """Add stock to existing batch or create new batch"""
        
        # Try to find existing batch with same details
        existing_batch = None
        if batch_number and expiry_date:
            existing_batch = InventoryBatch.objects.filter(
                store_id=store_id,
                formulation_id=formulation_id,
                batch_number=batch_number,
                expiry_date=expiry_date
            ).first()
        
        if existing_batch:
            # Add to existing batch
            existing_batch.quantity += quantity
            existing_batch.save()
            batch = existing_batch
        else:
            # Create new batch
            batch = InventoryBatch.objects.create(
                store_id=store_id,
                formulation_id=formulation_id,
                purchase_order_item_id=purchase_order_item_id,
                batch_number=batch_number or f"BATCH-{timezone.now().strftime('%Y%m%d%H%M%S')}",
                expiry_date=expiry_date or timezone.now().date().replace(year=timezone.now().year + 2),
                quantity=quantity
            )
        
        # Get the PURCHASE transaction type
        purchase_type = InventoryTransactionType.objects.get(code='PURCHASE')
        
        # Log transaction
        transaction_record = InventoryTransaction.objects.create(
            batch=batch,
            store_id=store_id,
            type=purchase_type,
            quantity_delta=quantity,
            reference_id=reference_id,
            reason=reason
        )
        
        return {
            'batch': batch,
            'transaction': transaction_record,
            'created_new_batch': existing_batch is None
        }

    @staticmethod
    @transaction.atomic
    def process_return(return_obj):
        """Process return and update inventory"""
        return_items = return_obj.items.all().select_related(
            'original_sale_item__formulation'
        )
        
        restocked_items = []
        
        for return_item in return_items:
            sale_item = return_item.original_sale_item
            
            # Convert return quantity to base units
            base_quantity = InventoryService.convert_to_base_units(
                sale_item.formulation.id,
                return_item.quantity,
                sale_item.unit.id
            )
            
            # Add back to inventory
            result = InventoryService.add_stock(
                store_id=return_obj.original_sale.store.id,
                formulation_id=sale_item.formulation.id,
                quantity=base_quantity,
                reference_id=str(return_obj.id),
                reason=f"Return from sale {return_obj.original_sale.id}"
            )
            
            restocked_items.append({
                'return_item': return_item,
                'restocked_quantity': base_quantity,
                'batch': result['batch']
            })
        
        return restocked_items

    @staticmethod
    @transaction.atomic
    def transfer_stock(from_store_id, to_store_id, formulation_id, quantity, 
                      user_id, reason="Store Transfer"):
        """Transfer stock between stores"""
        
        # Check availability in source store
        if not InventoryService.check_stock_availability(from_store_id, formulation_id, quantity):
            raise ValueError("Insufficient stock in source store")
        
        # Get store names for response
        from_store = Store.objects.get(id=from_store_id)
        to_store = Store.objects.get(id=to_store_id)
        formulation = MedicineFormulation.objects.get(id=formulation_id)
        
        # Deduct from source store
        deductions = InventoryService.deduct_stock(
            from_store_id, formulation_id, quantity, 
            f"TRANSFER-{timezone.now().strftime('%Y%m%d%H%M%S')}", 
            reason
        )
        
        # Add to destination store
        result = InventoryService.add_stock(
            to_store_id, formulation_id, quantity,
            f"TRANSFER-{timezone.now().strftime('%Y%m%d%H%M%S')}",
            reason
        )
        
        return {
            'transfer_id': f"TRANSFER-{timezone.now().strftime('%Y%m%d%H%M%S')}",
            'from_store_name': from_store.name,
            'to_store_name': to_store.name,
            'formulation_name': f"{formulation.medicine.name} {formulation.strength} {formulation.form}",
            'quantity_transferred': quantity,
            'deductions': deductions,
            'addition': result
        }

    @staticmethod
    @transaction.atomic
    def adjust_stock(store_id, batch_id, new_quantity, user_id, reason):
        """Manual stock adjustment"""
        try:
            batch = InventoryBatch.objects.get(id=batch_id, store_id=store_id)
            old_quantity = batch.quantity
            quantity_delta = new_quantity - old_quantity
            
            batch.quantity = new_quantity
            batch.save()
            
            # Log adjustment
            trans_type, created = InventoryTransactionType.objects.get_or_create(code='ADJUSTMENT',description="Stock adjustment",)
            transaction_record = InventoryTransaction.objects.create(
                batch=batch,
                store_id=store_id,
                type=trans_type,
                quantity_delta=quantity_delta,
                reference_id=f"ADJ-{user_id}-{timezone.now().strftime('%Y%m%d%H%M%S')}",
                reason=reason
            )
            
            # Get formulation name for response
            formulation = batch.formulation
            
            return {
                'adjustment_id': transaction_record.id,
                'formulation_name': f"{formulation.medicine.name} {formulation.strength} {formulation.form}",
                'quantity_adjusted': quantity_delta,
                'old_quantity': old_quantity,
                'new_quantity': new_quantity,
                'batch': batch
            }
        except InventoryBatch.DoesNotExist:
            raise ValueError("Batch not found in specified store")

class InitialInventoryService:
    """Service for handling initial inventory setup"""
    
    @staticmethod
    @transaction.atomic
    def setup_initial_inventory(tenant, user, inventory_data, skip_existing=False):
        """
        Set up initial inventory for a new pharmacy
        
        Args:
            tenant: Tenant instance
            user: User performing the setup
            inventory_data: Dictionary containing medicines, formulations, and stock
            skip_existing: Whether to skip existing medicines
        """
        results = {
            'medicines_created': 0,
            'formulations_created': 0,
            'stock_items_created': 0,
            'total_value': Decimal('0.00'),
            'errors': [],
            'warnings': []
        }
        
        medicines_data = inventory_data.get('medicines', [])
        units_data = inventory_data.get('units', [])
        
        # Create default units if not provided
        if not units_data:
            units_data = [
                {'name': 'Tablet', 'symbol': 'tab'},
                {'name': 'Capsule', 'symbol': 'cap'},
                {'name': 'Milliliter', 'symbol': 'ml'},
                {'name': 'Gram', 'symbol': 'g'},
                {'name': 'Unit', 'symbol': 'unit'}
            ]
        
        # Create units
        units_map = {}
        for unit_data in units_data:
            unit, created = Unit.objects.get_or_create(
                tenant=tenant,
                name=unit_data['name'],
                defaults={'symbol': unit_data.get('symbol', unit_data['name'][:3].upper())}
            )
            units_map[unit_data['name']] = unit
        
        # Process medicines
        for medicine_data in medicines_data:
            try:
                # Check if medicine already exists
                existing_medicine = Medicine.objects.filter(
                    tenant=tenant,
                    name=medicine_data['name']
                ).first()
                
                if existing_medicine and skip_existing:
                    results['warnings'].append(f"Medicine '{medicine_data['name']}' already exists, skipping")
                    continue
                
                # Create or get medicine
                if existing_medicine:
                    medicine = existing_medicine
                else:
                    medicine = Medicine.objects.create(
                        tenant=tenant,
                        name=medicine_data['name'],
                        description=medicine_data.get('description', '')
                    )
                    results['medicines_created'] += 1
                
                # Process formulations
                formulations_data = medicine_data.get('formulations', [])
                for formulation_data in formulations_data:
                    try:
                        # Check if formulation already exists
                        existing_formulation = MedicineFormulation.objects.filter(
                            medicine=medicine,
                            strength=formulation_data['strength'],
                            form=formulation_data['form'],
                            manufacturer=formulation_data['manufacturer']
                        ).first()
                        
                        if existing_formulation and skip_existing:
                            results['warnings'].append(
                                f"Formulation '{formulation_data['strength']} {formulation_data['form']}' "
                                f"for '{medicine.name}' already exists, skipping"
                            )
                            continue
                        
                        # Create or get formulation
                        if existing_formulation:
                            formulation = existing_formulation
                        else:
                            formulation = MedicineFormulation.objects.create(
                                medicine=medicine,
                                strength=formulation_data['strength'],
                                form=formulation_data['form'],
                                manufacturer=formulation_data['manufacturer'],
                                price_per_pack=formulation_data['price_per_pack'],
                                pack_size=formulation_data['pack_size'],
                                is_tax_inclusive=formulation_data.get('is_tax_inclusive', True),
                                tax_rate=formulation_data.get('tax_rate', Decimal('0.00')),
                                is_prescription_required=formulation_data.get('is_prescription_required', False)
                            )
                            results['formulations_created'] += 1
                        
                        # Process initial stock
                        initial_stock_data = formulation_data.get('initial_stock', [])
                        for stock_data in initial_stock_data:
                            try:
                                # Create batch
                                batch = InventoryBatch.objects.create(
                                    store_id=stock_data['store_id'],
                                    formulation=formulation,
                                    batch_number=stock_data['batch_number'],
                                    expiry_date=stock_data['expiry_date'],
                                    quantity=stock_data['quantity']
                                )
                                
                                # Create initial stock transaction
                                initial_stock_type = InventoryTransactionType.objects.get(code='INITIAL_STOCK')
                                InventoryTransaction.objects.create(
                                    batch=batch,
                                    store_id=stock_data['store_id'],
                                    type=initial_stock_type,
                                    quantity_delta=stock_data['quantity'],
                                    reference_id=f"INIT-{batch.id}",
                                    reason="Initial inventory setup"
                                )
                                
                                results['stock_items_created'] += 1
                                results['total_value'] += (
                                    formulation.price_per_pack * stock_data['quantity']
                                )
                                
                            except Exception as e:
                                results['errors'].append(
                                    f"Error creating stock for {medicine.name} - "
                                    f"{formulation.strength} {formulation.form}: {str(e)}"
                                )
                    
                    except Exception as e:
                        results['errors'].append(
                            f"Error creating formulation for {medicine.name}: {str(e)}"
                        )
            
            except Exception as e:
                results['errors'].append(f"Error creating medicine {medicine_data.get('name', 'Unknown')}: {str(e)}")
        
        return results
    
    @staticmethod
    def validate_inventory_data(inventory_data):
        """
        Validate inventory data before import
        
        Returns:
            dict: Validation results with errors and warnings
        """
        validation_results = {
            'is_valid': True,
            'errors': [],
            'warnings': [],
            'summary': {
                'total_medicines': 0,
                'total_formulations': 0,
                'total_stock_items': 0
            }
        }
        
        medicines_data = inventory_data.get('medicines', [])
        
        if not medicines_data:
            validation_results['errors'].append("No medicines provided")
            validation_results['is_valid'] = False
            return validation_results
        
        # Validate each medicine
        for i, medicine_data in enumerate(medicines_data):
            medicine_errors = []
            
            # Validate medicine name
            if not medicine_data.get('name'):
                medicine_errors.append("Medicine name is required")
            
            # Validate formulations
            formulations = medicine_data.get('formulations', [])
            if not formulations:
                medicine_errors.append("At least one formulation is required")
            
            for j, formulation_data in enumerate(formulations):
                formulation_errors = []
                
                # Validate required fields
                required_fields = ['strength', 'form', 'manufacturer', 'price_per_pack', 'pack_size']
                for field in required_fields:
                    if not formulation_data.get(field):
                        formulation_errors.append(f"{field.replace('_', ' ').title()} is required")
                
                # Validate price
                if formulation_data.get('price_per_pack'):
                    try:
                        price = Decimal(str(formulation_data['price_per_pack']))
                        if price <= 0:
                            formulation_errors.append("Price must be greater than zero")
                    except:
                        formulation_errors.append("Invalid price format")
                
                # Validate pack size
                if formulation_data.get('pack_size'):
                    try:
                        pack_size = int(formulation_data['pack_size'])
                        if pack_size <= 0:
                            formulation_errors.append("Pack size must be greater than zero")
                    except:
                        formulation_errors.append("Invalid pack size format")
                
                # Validate initial stock
                initial_stock = formulation_data.get('initial_stock', [])
                for k, stock_data in enumerate(initial_stock):
                    stock_errors = []
                    
                    # Validate required stock fields
                    stock_required_fields = ['store_id', 'batch_number', 'expiry_date', 'quantity']
                    for field in stock_required_fields:
                        if not stock_data.get(field):
                            stock_errors.append(f"{field.replace('_', ' ').title()} is required")
                    
                    # Validate quantity
                    if stock_data.get('quantity'):
                        try:
                            quantity = int(stock_data['quantity'])
                            if quantity <= 0:
                                stock_errors.append("Quantity must be greater than zero")
                        except:
                            stock_errors.append("Invalid quantity format")
                    
                    # Validate expiry date
                    if stock_data.get('expiry_date'):
                        try:
                            from datetime import datetime
                            expiry_date = datetime.strptime(stock_data['expiry_date'], '%Y-%m-%d').date()
                            if expiry_date < timezone.now().date():
                                stock_errors.append("Expiry date cannot be in the past")
                        except:
                            stock_errors.append("Invalid expiry date format (use YYYY-MM-DD)")
                    
                    if stock_errors:
                        validation_results['errors'].append(
                            f"Medicine {i+1}, Formulation {j+1}, Stock {k+1}: {', '.join(stock_errors)}"
                        )
                        validation_results['is_valid'] = False
                    else:
                        validation_results['summary']['total_stock_items'] += 1
                
                if formulation_errors:
                    validation_results['errors'].append(
                        f"Medicine {i+1}, Formulation {j+1}: {', '.join(formulation_errors)}"
                    )
                    validation_results['is_valid'] = False
                else:
                    validation_results['summary']['total_formulations'] += 1
            
            if medicine_errors:
                validation_results['errors'].append(
                    f"Medicine {i+1}: {', '.join(medicine_errors)}"
                )
                validation_results['is_valid'] = False
            else:
                validation_results['summary']['total_medicines'] += 1
        
        return validation_results
    
    @staticmethod
    def generate_inventory_template():
        """
        Generate a template for initial inventory import
        
        Returns:
            dict: Template structure with sample data
        """
        return {
            "template_version": "1.0",
            "description": "Initial inventory setup template for pharmacy management system",
            "sample_data": {
                "medicines": [
                    {
                        "name": "Paracetamol",
                        "description": "Pain reliever and fever reducer",
                        "formulations": [
                            {
                                "strength": "500mg",
                                "form": "Tablet",
                                "manufacturer": "ABC Pharmaceuticals",
                                "price_per_pack": "5.99",
                                "pack_size": 20,
                                "is_tax_inclusive": True,
                                "tax_rate": "0.08",
                                "is_prescription_required": False,
                                "initial_stock": [
                                    {
                                        "store_id": "uuid-store-id",
                                        "batch_number": "BATCH001",
                                        "expiry_date": "2025-12-31",
                                        "quantity": 100,
                                        "unit_cost": "3.50",
                                        "supplier_name": "ABC Pharmaceuticals"
                                    }
                                ]
                            }
                        ]
                    }
                ],
                "units": [
                    {"name": "Tablet", "symbol": "tab"},
                    {"name": "Capsule", "symbol": "cap"},
                    {"name": "Milliliter", "symbol": "ml"},
                    {"name": "Gram", "symbol": "g"},
                    {"name": "Unit", "symbol": "unit"}
                ]
            },
            "instructions": [
                "1. Replace sample data with your actual inventory",
                "2. Ensure all required fields are filled",
                "3. Use valid store IDs from your system",
                "4. Set appropriate expiry dates (future dates only)",
                "5. Use positive quantities and prices",
                "6. Validate data before import"
            ],
            "required_fields": {
                "medicine": ["name"],
                "formulation": ["strength", "form", "manufacturer", "price_per_pack", "pack_size"],
                "stock": ["store_id", "batch_number", "expiry_date", "quantity"]
            }
        }
    
    @staticmethod
    def get_inventory_summary(tenant):
        """
        Get summary of current inventory for a tenant
        
        Returns:
            dict: Inventory summary statistics
        """
        medicines = Medicine.objects.filter(tenant=tenant)
        formulations = MedicineFormulation.objects.filter(medicine__tenant=tenant)
        batches = InventoryBatch.objects.filter(formulation__medicine__tenant=tenant)
        
        total_value = Decimal('0.00')
        for batch in batches:
            total_value += batch.formulation.price_per_pack * batch.quantity
        
        return {
            'total_medicines': medicines.count(),
            'total_formulations': formulations.count(),
            'total_stock_items': batches.count(),
            'total_value': total_value,
            'low_stock_items': batches.filter(quantity__lt=10).count(),
            'expiring_soon': batches.filter(expiry_date__lte=timezone.now().date() + timezone.timedelta(days=30)).count()
        }