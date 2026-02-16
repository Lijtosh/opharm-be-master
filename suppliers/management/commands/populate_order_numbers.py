from django.core.management.base import BaseCommand
from django.utils import timezone
from suppliers.models import PurchaseOrder


class Command(BaseCommand):
    help = 'Populate order numbers for existing purchase orders'

    def handle(self, *args, **options):
        # Get all purchase orders without order numbers
        orders_without_numbers = PurchaseOrder.objects.filter(order_number__isnull=True)
        
        if not orders_without_numbers.exists():
            self.stdout.write(
                self.style.SUCCESS('All purchase orders already have order numbers.')
            )
            return
        
        self.stdout.write(f'Found {orders_without_numbers.count()} orders without order numbers.')
        
        # Group orders by store and creation date
        for order in orders_without_numbers:
            # Generate order number based on creation date
            date_prefix = order.created_at.strftime('%Y%m%d')
            
            # Count orders created on the same date for this store
            same_date_orders = PurchaseOrder.objects.filter(
                store=order.store,
                created_at__date=order.created_at.date()
            ).exclude(order_number__isnull=True)
            
            # Count how many orders with order numbers exist for this date/store
            existing_count = same_date_orders.count()
            
            # Generate new order number
            new_order_number = f"PO-{date_prefix}-{(existing_count + 1):04d}"
            
            # Ensure uniqueness by checking if this order number already exists
            counter = 1
            while PurchaseOrder.objects.filter(order_number=new_order_number).exists():
                new_order_number = f"PO-{date_prefix}-{(existing_count + 1 + counter):04d}"
                counter += 1
            
            # Update the order
            order.order_number = new_order_number
            order.save(update_fields=['order_number'])
            
            self.stdout.write(f'Updated order {order.id} with order number: {new_order_number}')
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully populated order numbers for {orders_without_numbers.count()} orders.')
        ) 