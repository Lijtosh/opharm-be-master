from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from datetime import timedelta
from .models import CheckoutSession, SubscriptionPayment, Invoice
from .services import BillingService
import logging

logger = logging.getLogger(__name__)

@receiver(post_save, sender=CheckoutSession)
def handle_checkout_session_completion(sender, instance, created, **kwargs):
    """
    Handle subscription updates when checkout session is completed
    """
    # Only process when status changes to 'completed' and not a new creation
    if instance.status == 'completed' and not created:
        logger.info(f"🎯 Processing completed checkout session: {instance.checkout_session_id}")
        
        # Check if already processed to prevent duplicate processing
        if instance.metadata and instance.metadata.get('signal_processed'):
            logger.info(f"Session already processed by signal: {instance.checkout_session_id}")
            return
        
        try:
            if instance.action_type == 'upgrade':
                _handle_subscription_upgrade(instance)
            elif instance.action_type == 'renewal':
                _handle_subscription_renewal(instance)
            else:
                logger.warning(f"Unknown action type: {instance.action_type}")
                return
            
            # Mark as processed to prevent duplicate processing
            if not instance.metadata:
                instance.metadata = {}
            instance.metadata['signal_processed'] = True
            instance.metadata['signal_processed_at'] = timezone.now().isoformat()
            instance.save()
            
            logger.info(f"✅ Signal processing completed for session: {instance.checkout_session_id}")
                
        except Exception as e:
            logger.error(f"❌ Error processing checkout session completion: {e}")
            # Mark session as failed
            instance.mark_as_failed()
            # Log the error in metadata
            if not instance.metadata:
                instance.metadata = {}
            instance.metadata['signal_error'] = str(e)
            instance.metadata['signal_error_at'] = timezone.now().isoformat()
            instance.save()

def _handle_subscription_upgrade(checkout_session):
    """Handle subscription upgrade"""
    logger.info(f"🔄 Processing subscription upgrade for session: {checkout_session.checkout_session_id}")
    
    # Get the new plan
    if not checkout_session.plan:
        logger.error("No plan specified for upgrade")
        return
    
    # Update subscription
    subscription = checkout_session.subscription
    subscription.plan = checkout_session.plan
    subscription.status = 'active'
    subscription.current_period_start = timezone.now()
    subscription.current_period_end = timezone.now() + timedelta(days=30)
    subscription.next_billing_date = timezone.now() + timedelta(days=30)
    subscription.last_payment_amount = checkout_session.amount
    subscription.last_payment_date = timezone.now()
    subscription.save()
    
    logger.info(f"✅ Subscription upgraded to {checkout_session.plan.name}")
    
    # Generate invoice
    _create_upgrade_invoice(checkout_session, subscription)
    
    # Create payment record
    _create_payment_record(checkout_session, subscription)

def _handle_subscription_renewal(checkout_session):
    """Handle subscription renewal"""
    logger.info(f"🔄 Processing subscription renewal for session: {checkout_session.checkout_session_id}")
    
    # Update subscription dates
    subscription = checkout_session.subscription
    old_period_end = subscription.current_period_end
    subscription.current_period_start = subscription.next_billing_date or subscription.current_period_end
    subscription.current_period_end = subscription.current_period_start + timedelta(days=30)
    subscription.next_billing_date = subscription.current_period_end
    subscription.status = 'active'
    subscription.last_payment_amount = checkout_session.amount
    subscription.last_payment_date = timezone.now()
    subscription.save()
    
    logger.info(f"✅ Subscription renewed until {subscription.current_period_end}")
    
    # Generate invoice
    _create_renewal_invoice(checkout_session, subscription)
    
    # Create payment record
    _create_payment_record(checkout_session, subscription)

def _create_upgrade_invoice(checkout_session, subscription):
    """Create invoice for upgrade"""
    try:
        invoice_data = BillingService.generate_invoice(subscription, timezone.now().date())
        
        invoice = Invoice.objects.create(
            invoice_number=f"INV-UPGRADE-{str(subscription.tenant.id)[:8]}-{timezone.now().strftime('%Y%m%d%H%M%S')}",
            tenant=checkout_session.tenant,
            subscription=subscription,
            billing_date=invoice_data['billing_date'],
            due_date=invoice_data['due_date'],
            billing_period_start=invoice_data['billing_period']['start'],
            billing_period_end=invoice_data['billing_period']['end'],
            subtotal=invoice_data['summary']['subtotal'],
            discount_amount=invoice_data['summary']['discount'],
            tax_amount=invoice_data['summary']['tax'],
            total_amount=invoice_data['summary']['total'],
            currency=invoice_data['currency'],
            status='paid',
            generated_by_task=False,
            paid_at=timezone.now(),
            line_items_data={'line_items': invoice_data['line_items']},
            notes=f'Upgrade invoice for {checkout_session.plan.name} - Session: {checkout_session.checkout_session_id}'
        )
        
        logger.info(f"📄 Created upgrade invoice: {invoice.invoice_number}")
        
    except Exception as e:
        logger.error(f"❌ Error creating upgrade invoice: {e}")

def _create_renewal_invoice(checkout_session, subscription):
    """Create invoice for renewal"""
    try:
        invoice_data = BillingService.generate_invoice(subscription, timezone.now().date())
        
        invoice = Invoice.objects.create(
            invoice_number=f"INV-RENEW-{str(subscription.tenant.id)[:8]}-{timezone.now().strftime('%Y%m%d%H%M%S')}",
            tenant=checkout_session.tenant,
            subscription=subscription,
            billing_date=invoice_data['billing_date'],
            due_date=invoice_data['due_date'],
            billing_period_start=invoice_data['billing_period']['start'],
            billing_period_end=invoice_data['billing_period']['end'],
            subtotal=invoice_data['summary']['subtotal'],
            discount_amount=invoice_data['summary']['discount'],
            tax_amount=invoice_data['summary']['tax'],
            total_amount=invoice_data['summary']['total'],
            currency=invoice_data['currency'],
            status='paid',
            generated_by_task=False,
            paid_at=timezone.now(),
            line_items_data={'line_items': invoice_data['line_items']},
            notes=f'Renewal invoice for {subscription.plan.name} - Session: {checkout_session.checkout_session_id}'
        )
        
        logger.info(f"📄 Created renewal invoice: {invoice.invoice_number}")
        
    except Exception as e:
        logger.error(f"❌ Error creating renewal invoice: {e}")

def _create_payment_record(checkout_session, subscription):
    """Create payment record"""
    try:
        payment = SubscriptionPayment.objects.create(
            tenant=checkout_session.tenant,
            subscription=subscription,
            amount=checkout_session.amount,
            currency=checkout_session.currency,
            status='completed',
            payment_method=checkout_session.payment_method,
            external_reference=checkout_session.external_reference or checkout_session.payment_intent_id,
            paid_at=timezone.now(),
            notes=f'{checkout_session.action_type.title()} payment for {subscription.plan.name} - Session: {checkout_session.checkout_session_id}'
        )
        
        logger.info(f"💰 Created payment record: {payment.id}")
        
    except Exception as e:
        logger.error(f"❌ Error creating payment record: {e}")
