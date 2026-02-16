import uuid
from django.db import models
from decimal import Decimal
from django.utils import timezone

class Tenant(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    name = models.CharField(max_length=255)
    schema_name = models.CharField(max_length=63, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class Store(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    address = models.TextField()
    phone = models.CharField(max_length=20)
    store_code = models.CharField(max_length=10, unique=True, help_text="Unique store code for POS access")
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.name} ({self.store_code})"

class Role(models.Model):
    code = models.CharField(max_length=50, primary_key=True)
    display_name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.display_name

class PaymentMethod(models.Model):
    code = models.CharField(max_length=50, primary_key=True)
    display_name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.display_name

class InventoryTransactionType(models.Model):
    code = models.CharField(max_length=50, primary_key=True)
    description = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.description

class AlertType(models.Model):
    code = models.CharField(max_length=50, primary_key=True)
    description = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return self.description

class SubscriptionPlan(models.Model):
    TIER_CHOICES = [
        ('tier1', 'Tier 1'),
        ('tier2', 'Tier 2'),
        ('tier3', 'Tier 3'),
        ('tier4', 'Tier 4'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    name = models.CharField(max_length=50)
    tier = models.CharField(max_length=10, choices=TIER_CHOICES)
    price_per_month = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    included_users = models.IntegerField(default=1)
    included_stores = models.IntegerField(default=1)
    extra_user_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    extra_store_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    features = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.name} ({self.get_tier_display()})"

class TenantSubscription(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('trial', 'Trial'),
        ('past_due', 'Past Due'),
        ('canceled', 'Canceled'),
        ('expired', 'Expired'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.OneToOneField(Tenant, on_delete=models.CASCADE, related_name='subscription')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.PROTECT)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    current_period_start = models.DateTimeField()
    current_period_end = models.DateTimeField()
    users_limit = models.IntegerField(default=1)
    stores_limit = models.IntegerField(default=1)
    extra_users = models.IntegerField(default=0)
    extra_stores = models.IntegerField(default=0)
    next_billing_date = models.DateTimeField(null=True, blank=True)
    last_payment_amount = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    last_payment_date = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.tenant.name} - {self.plan.name} ({self.status})"
    
    def is_trial_expired(self):
        """Check if trial subscription has expired"""
        if self.status == 'trial':
            return timezone.now() > self.current_period_end
        return False
    
    def is_subscription_active(self):
        """Check if subscription is active and not expired"""
        if self.status in ['expired', 'canceled']:
            return False
        if self.status == 'trial':
            return not self.is_trial_expired()
        return self.status == 'active'
    
    def days_until_expiry(self):
        """Calculate days remaining until expiration"""
        if self.current_period_end:
            delta = self.current_period_end - timezone.now()
            return max(0, delta.days)
        return 0

class SubscriptionPayment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
        ('canceled', 'Canceled'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    subscription = models.ForeignKey(TenantSubscription, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='USD')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_method = models.CharField(max_length=50, blank=True)  # e.g., 'stripe', 'paypal', 'manual'
    external_reference = models.CharField(max_length=100, blank=True)  # e.g., Stripe/PayPal transaction ID
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.tenant.name} - ${self.amount} ({self.status})"

    class Meta:
        ordering = ['-created_at']


class CheckoutSession(models.Model):
    """Model to track checkout sessions for subscription payments"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('expired', 'Expired'),
        ('canceled', 'Canceled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    checkout_session_id = models.CharField(max_length=100, unique=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    subscription = models.ForeignKey(TenantSubscription, on_delete=models.CASCADE)
    action_type = models.CharField(max_length=20, choices=[('upgrade', 'Upgrade'), ('renewal', 'Renewal')])
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='USD')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_intent_id = models.CharField(max_length=100, blank=True)
    payment_method = models.CharField(max_length=50, default='stripe', help_text="Payment method used (stripe, mpesa, card, wallet)")
    external_reference = models.CharField(max_length=100, blank=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    metadata = models.JSONField(default=dict)

    def __str__(self):
        return f"{self.tenant.name} - {self.action_type} - {self.status}"

    class Meta:
        ordering = ['-created_at']

    @property
    def is_expired(self):
        """Check if the checkout session has expired"""
        return timezone.now() > self.expires_at

    def mark_as_processing(self, payment_intent_id):
        """Mark session as processing"""
        self.status = 'processing'
        self.payment_intent_id = payment_intent_id
        self.save()
        # Send WebSocket notification
        self._notify_status_update('processing', {'payment_intent_id': payment_intent_id})

    def mark_as_completed(self, external_reference=None):
        """Mark session as completed"""
        self.status = 'completed'
        if external_reference:
            self.external_reference = external_reference
        self.save()
        # Send WebSocket notification
        self._notify_completion(external_reference)

    def update_payment_status(self, payment_status, transaction_id=None, payment_data=None):
        """Update payment status from payment gateway"""
        self.payment_status = payment_status
        
        if transaction_id:
            self.payment_intent_id = transaction_id
            
        if payment_data:
            # Store additional payment gateway data
            if not self.metadata:
                self.metadata = {}
            self.metadata['payment_gateway_data'] = payment_data
            
        self.save()
        
        # Send WebSocket notification with payment status
        self._notify_payment_status_update(payment_status, transaction_id, payment_data)

    def mark_as_failed(self):
        """Mark session as failed"""
        self.status = 'failed'
        self.save()
        # Send WebSocket notification
        self._notify_failure()

    def mark_as_expired(self):
        """Mark session as expired"""
        self.status = 'expired'
        self.save()
        # Send WebSocket notification
        self._notify_status_update('expired')

    def is_signal_processed(self):
        """Check if this session has been processed by the signal"""
        return self.metadata and self.metadata.get('signal_processed', False)

    def get_signal_processing_status(self):
        """Get signal processing status and details"""
        if not self.metadata:
            return {
                'processed': False,
                'error': None,
                'processed_at': None,
                'error_at': None
            }
        
        return {
            'processed': self.metadata.get('signal_processed', False),
            'error': self.metadata.get('signal_error'),
            'processed_at': self.metadata.get('signal_processed_at'),
            'error_at': self.metadata.get('signal_error_at')
        }

    def _notify_status_update(self, status, details=None):
        """Send WebSocket notification for status update"""
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            from .consumers import CheckoutSessionNotifier
            
            channel_layer = get_channel_layer()
            
            # Use async_to_sync for proper async handling
            async_to_sync(CheckoutSessionNotifier.notify_status_update)(
                self.checkout_session_id,
                status,
                details
            )
        except Exception as e:
            # Log error but don't fail the main operation
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to send WebSocket notification: {e}")

    def _notify_completion(self, external_reference=None):
        """Send WebSocket notification for completion"""
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            from .consumers import CheckoutSessionNotifier
            
            channel_layer = get_channel_layer()
            
            # Use async_to_sync for proper async handling
            async_to_sync(CheckoutSessionNotifier.notify_completion)(
                self.checkout_session_id,
                self.subscription.id,
                self.tenant.id,
                self.amount,
                self.currency,
                {'external_reference': external_reference} if external_reference else None
            )
        except Exception as e:
            # Log error but don't fail the main operation
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to send WebSocket completion notification: {e}")

    def _notify_failure(self):
        """Send WebSocket notification for failure"""
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            from .consumers import CheckoutSessionNotifier
            
            channel_layer = get_channel_layer()
            
            # Use async_to_sync for proper async handling
            async_to_sync(CheckoutSessionNotifier.notify_failure)(
                self.checkout_session_id
            )
        except Exception as e:
            # Log error but don't fail the main operation
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to send WebSocket failure notification: {e}")

    def _notify_payment_status_update(self, payment_status, transaction_id=None, payment_data=None):
        """Send WebSocket notification for payment status update"""
        try:
            from channels.layers import get_channel_layer
            from asgiref.sync import async_to_sync
            from .consumers import CheckoutSessionNotifier
            
            channel_layer = get_channel_layer()
            
            # Prepare notification data
            details = {
                'transaction_id': transaction_id,
                'payment_status': payment_status
            }
            
            if payment_data:
                details.update(payment_data)
            
            # Use async_to_sync for proper async handling
            async_to_sync(CheckoutSessionNotifier.notify_payment_status_update)(
                self.checkout_session_id,
                payment_status,
                details
            )
        except Exception as e:
            # Log error but don't fail the main operation
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to send WebSocket payment status notification: {e}")


class Invoice(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('sent', 'Sent'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
        ('canceled', 'Canceled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    invoice_number = models.CharField(max_length=50, unique=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    subscription = models.ForeignKey(TenantSubscription, on_delete=models.CASCADE, related_name='invoices')
    
    # Billing details
    billing_date = models.DateField()
    due_date = models.DateField()
    billing_period_start = models.DateTimeField()
    billing_period_end = models.DateTimeField()
    
    # Amount details
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='USD')
    
    # Status and metadata
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    generated_by_task = models.BooleanField(default=False)  # Whether generated by Celery task
    sent_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Additional data
    line_items_data = models.JSONField(default=dict)  # Store line items as JSON
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.invoice_number} - {self.tenant.name} - ${self.total_amount}"

    class Meta:
        ordering = ['-billing_date', '-created_at']
        indexes = [
            models.Index(fields=['tenant', 'status']),
            models.Index(fields=['billing_date']),
            models.Index(fields=['due_date']),
            models.Index(fields=['generated_by_task']),
        ]

    @property
    def is_overdue(self):
        """Check if invoice is overdue"""
        return self.status == 'sent' and timezone.now().date() > self.due_date

    @property
    def days_overdue(self):
        """Get number of days overdue"""
        if self.is_overdue:
            return (timezone.now().date() - self.due_date).days
        return 0

    def mark_as_sent(self):
        """Mark invoice as sent"""
        self.status = 'sent'
        self.sent_at = timezone.now()
        self.save()

    def mark_as_paid(self):
        """Mark invoice as paid"""
        self.status = 'paid'
        self.paid_at = timezone.now()
        self.save()

    def get_line_items(self):
        """Get line items from JSON data"""
        return self.line_items_data.get('line_items', [])

    def set_line_items(self, line_items):
        """Set line items as JSON data"""
        self.line_items_data = {'line_items': line_items}
        self.save()