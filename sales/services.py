from django.db import transaction
from decimal import Decimal
from .models import Sale, SaleItem, Return, ReturnItem, Payment, LedgerEntry
from inventory.services import InventoryService

class PaymentService:
    """Service for handling payment operations"""
    
    @staticmethod
    @transaction.atomic
    def create_sale_payment(sale, payment_method, amount, user, reference=None, transaction_code=None, notes=None):
        """
        Create payment record for a sale
        
        Args:
            sale: Sale instance
            payment_method: PaymentMethod instance or code
            amount: Payment amount
            user: User who received the payment
            reference: Optional internal reference number
            transaction_code: Optional external transaction code (Mpesa, Opay, etc.)
            notes: Optional notes
        
        Returns:
            Payment: Created payment record
        """
        # Handle payment method (can be instance or code)
        if isinstance(payment_method, str):
            from core.models import PaymentMethod
            payment_method = PaymentMethod.objects.get(code=payment_method)
        
        # Create payment record
        payment = Payment.objects.create(
            store=sale.store,
            payment_type='sale',
            sale=sale,
            amount=amount,
            payment_method=payment_method,
            received_by=user,
            reference=reference or f"PAY{sale.id}",
            transaction_code=transaction_code,
            notes=notes or f"Sale payment - {sale.id}"
        )
        
        # Create ledger entry
        LedgerService.create_credit_entry(
            store=sale.store,
            amount=amount,
            payment=payment,
            description=f"Sale payment - {sale.id}"
        )
        
        return payment
    
    @staticmethod
    @transaction.atomic
    def create_return_payment(return_record, payment_method, amount, user, reference=None, transaction_code=None, notes=None):
        """
        Create payment record for a return (refund)
        
        Args:
            return_record: Return instance
            payment_method: PaymentMethod instance or code
            amount: Refund amount
            user: User who processed the refund
            reference: Optional internal reference number
            transaction_code: Optional external transaction code (Mpesa, Opay, etc.)
            notes: Optional notes
        
        Returns:
            Payment: Created payment record
        """
        # Handle payment method (can be instance or code)
        if isinstance(payment_method, str):
            from core.models import PaymentMethod
            payment_method = PaymentMethod.objects.get(code=payment_method)
        
        # Create payment record
        payment = Payment.objects.create(
            store=return_record.original_sale.store,
            payment_type='return',
            return_record=return_record,
            amount=amount,
            payment_method=payment_method,
            received_by=user,
            reference=reference or f"REF{return_record.id}",
            transaction_code=transaction_code,
            notes=notes or f"Return refund - {return_record.id}"
        )
        
        # Create ledger entry (debit for refund)
        LedgerService.create_debit_entry(
            store=return_record.original_sale.store,
            amount=amount,
            payment=payment,
            description=f"Return refund - {return_record.id}"
        )
        
        return payment
    
    @staticmethod
    def get_payment_summary(store, date_from=None, date_to=None):
        """
        Get payment summary for a store
        
        Args:
            store: Store instance
            date_from: Start date (optional)
            date_to: End date (optional)
        
        Returns:
            dict: Payment summary
        """
        filters = {'store': store}
        if date_from:
            filters['created_at__gte'] = date_from
        if date_to:
            filters['created_at__lte'] = date_to
        
        payments = Payment.objects.filter(**filters)
        
        summary = {
            'total_payments': payments.count(),
            'total_amount': sum(p.amount for p in payments),
            'by_payment_type': {},
            'by_payment_method': {},
            'by_date': {}
        }
        
        # Group by payment type
        for payment in payments:
            payment_type = payment.get_payment_type_display()
            if payment_type not in summary['by_payment_type']:
                summary['by_payment_type'][payment_type] = {'count': 0, 'amount': Decimal('0.00')}
            summary['by_payment_type'][payment_type]['count'] += 1
            summary['by_payment_type'][payment_type]['amount'] += payment.amount
        
        # Group by payment method
        for payment in payments:
            method = payment.payment_method.display_name
            if method not in summary['by_payment_method']:
                summary['by_payment_method'][method] = {'count': 0, 'amount': Decimal('0.00')}
            summary['by_payment_method'][method]['count'] += 1
            summary['by_payment_method'][method]['amount'] += payment.amount
        
        return summary

class LedgerService:
    """Service for handling ledger operations"""
    
    @staticmethod
    @transaction.atomic
    def create_credit_entry(store, amount, payment=None, description=""):
        """
        Create a credit entry in the ledger
        
        Args:
            store: Store instance
            amount: Credit amount
            payment: Optional payment reference
            description: Entry description
        
        Returns:
            LedgerEntry: Created ledger entry
        """
        # Get current balance
        last_entry = LedgerEntry.objects.filter(store=store).order_by('-date').first()
        current_balance = last_entry.balance_after if last_entry else Decimal('0.00')
        
        # Create new entry
        entry = LedgerEntry.objects.create(
            store=store,
            entry_type='credit',
            amount=amount,
            payment=payment,
            description=description,
            balance_after=current_balance + amount
        )
        
        return entry
    
    @staticmethod
    @transaction.atomic
    def create_debit_entry(store, amount, payment=None, description=""):
        """
        Create a debit entry in the ledger
        
        Args:
            store: Store instance
            amount: Debit amount
            payment: Optional payment reference
            description: Entry description
        
        Returns:
            LedgerEntry: Created ledger entry
        """
        # Get current balance
        last_entry = LedgerEntry.objects.filter(store=store).order_by('-date').first()
        current_balance = last_entry.balance_after if last_entry else Decimal('0.00')
        
        # Create new entry
        entry = LedgerEntry.objects.create(
            store=store,
            entry_type='debit',
            amount=amount,
            payment=payment,
            description=description,
            balance_after=current_balance - amount
        )
        
        return entry
    
    @staticmethod
    def get_store_balance(store):
        """
        Get current balance for a store
        
        Args:
            store: Store instance
        
        Returns:
            Decimal: Current balance
        """
        last_entry = LedgerEntry.objects.filter(store=store).order_by('-date').first()
        return last_entry.balance_after if last_entry else Decimal('0.00')
    
    @staticmethod
    def get_ledger_summary(store, date_from=None, date_to=None):
        """
        Get ledger summary for a store
        
        Args:
            store: Store instance
            date_from: Start date (optional)
            date_to: End date (optional)
        
        Returns:
            dict: Ledger summary
        """
        filters = {'store': store}
        if date_from:
            filters['date__gte'] = date_from
        if date_to:
            filters['date__lte'] = date_to
        
        entries = LedgerEntry.objects.filter(**filters).order_by('date')
        
        summary = {
            'total_entries': entries.count(),
            'total_credits': sum(e.amount for e in entries if e.entry_type == 'credit'),
            'total_debits': sum(e.amount for e in entries if e.entry_type == 'debit'),
            'current_balance': LedgerService.get_store_balance(store),
            'entries': []
        }
        
        for entry in entries:
            summary['entries'].append({
                'id': str(entry.id),
                'date': entry.date,
                'entry_type': entry.entry_type,
                'amount': entry.amount,
                'description': entry.description,
                'balance_after': entry.balance_after,
                'payment_reference': entry.payment.reference if entry.payment else None
            })
        
        return summary

class SalesService:
    @staticmethod
    @transaction.atomic
    def create_sale(store_id, user_id, items_data, payment_data):
        """Create sale with store-specific inventory validation"""
        total_amount = Decimal('0.00')
        
        # Validate stock and calculate total for specific store
        for item in items_data:
            base_quantity = InventoryService.convert_to_base_units(
                item['formulation_id'],
                item['quantity'],
                item['unit_id']
            )
            
            if not InventoryService.check_stock_availability(
                store_id, item['formulation_id'], base_quantity
            ):
                raise ValueError(f"Insufficient stock in store for {item['formulation_id']}")
            
            total_amount += item['unit_price'] * item['quantity']
        
        # Create sale
        sale = Sale.objects.create(
            store_id=store_id,
            user_id=user_id,
            total_amount=total_amount,
            payment_method_id=payment_data['method'],
            amount_tendered=payment_data['tendered'],
            change=payment_data['tendered'] - total_amount
        )
        
        # Create sale items and deduct stock from specific store
        for item in items_data:
            SaleItem.objects.create(
                sale=sale,
                formulation_id=item['formulation_id'],
                unit_id=item['unit_id'],
                quantity=item['quantity'],
                unit_price=item['unit_price'],
                total_price=item['unit_price'] * item['quantity']
            )
            
            base_quantity = InventoryService.convert_to_base_units(
                item['formulation_id'],
                item['quantity'],
                item['unit_id']
            )
            
            InventoryService.deduct_stock(
                store_id, item['formulation_id'], base_quantity, str(sale.id)
            )
        
        # Create payment record
        PaymentService.create_sale_payment(
            sale=sale,
            payment_method=payment_data['method'],
            amount=total_amount,
            user_id=user_id,
            transaction_code=payment_data.get('transaction_code'),
            notes=payment_data.get('notes')
        )
        
        return sale

    @staticmethod
    @transaction.atomic
    def process_return(original_sale_id, user_id, return_items_data):
        """Process return and update inventory"""
        try:
            original_sale = Sale.objects.get(id=original_sale_id)
        except Sale.DoesNotExist:
            raise ValueError("Original sale not found")
        
        # Calculate total refund
        total_refund = Decimal('0.00')
        return_items = []
        
        for item_data in return_items_data:
            try:
                sale_item = SaleItem.objects.get(
                    id=item_data['sale_item_id'],
                    sale=original_sale
                )
            except SaleItem.DoesNotExist:
                raise ValueError(f"Sale item {item_data['sale_item_id']} not found")
            
            return_quantity = item_data['quantity']
            if return_quantity > sale_item.quantity:
                raise ValueError(f"Return quantity exceeds original sale quantity")
            
            # Calculate refund amount (proportional)
            refund_amount = (sale_item.unit_price * return_quantity)
            total_refund += refund_amount
            
            return_items.append({
                'sale_item': sale_item,
                'quantity': return_quantity,
                'refund_amount': refund_amount
            })
        
        # Create return record
        return_record = Return.objects.create(
            original_sale=original_sale,
            user_id=user_id,
            total_refund=total_refund
        )
        
        # Create return items and update inventory
        for item in return_items:
            ReturnItem.objects.create(
                return_record=return_record,
                original_sale_item=item['sale_item'],
                quantity=item['quantity']
            )
        
        # Process inventory updates
        InventoryService.process_return(return_record)
        
        # Create payment record for refund
        PaymentService.create_return_payment(
            return_record=return_record,
            payment_method=original_sale.payment_method,
            amount=total_refund,
            user_id=user_id,
            transaction_code=return_items_data.get('transaction_code'),
            notes=f"Refund for return {return_record.id}"
        )
        
        return return_record

    @staticmethod
    def get_store_sales_summary(store_id, date_from=None, date_to=None):
        """Get sales summary for specific store"""
        filters = {'store_id': store_id}
        
        if date_from:
            filters['created_at__gte'] = date_from
        if date_to:
            filters['created_at__lte'] = date_to
        
        sales = Sale.objects.filter(**filters).select_related('user', 'payment_method')
        
        total_sales = sum(sale.total_amount for sale in sales)
        total_transactions = sales.count()
        
        # Group by payment method
        payment_summary = {}
        for sale in sales:
            method = sale.payment_method.display_name
            if method not in payment_summary:
                payment_summary[method] = {'count': 0, 'amount': Decimal('0.00')}
            payment_summary[method]['count'] += 1
            payment_summary[method]['amount'] += sale.total_amount
        
        return {
            'store_id': store_id,
            'total_sales': total_sales,
            'total_transactions': total_transactions,
            'payment_summary': payment_summary,
            'period': {'from': date_from, 'to': date_to}
        }