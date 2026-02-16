from celery import shared_task
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal
from .models import TenantSubscription, SubscriptionPayment, Invoice
from .services import BillingService
import logging

logger = logging.getLogger(__name__)

@shared_task
def calculate_upcoming_bills():
    """
    Calculate upcoming bills for all active subscriptions
    Runs daily to update billing calculations
    """
    try:
        active_subscriptions = TenantSubscription.objects.filter(
            status__in=['active', 'trial']
        ).select_related('tenant', 'plan')
        
        logger.info(f"Calculating upcoming bills for {active_subscriptions.count()} subscriptions")
        
        for subscription in active_subscriptions:
            try:
                # Calculate bill for next billing period
                next_billing_date = subscription.next_billing_date or subscription.current_period_end
                bill_calculation = BillingService.calculate_subscription_bill(subscription, next_billing_date.date())
                
                # Store the calculation in subscription notes or create a billing record
                subscription.notes = f"Next bill: ${bill_calculation['cost_breakdown']['total']} (calculated on {timezone.now().strftime('%Y-%m-%d')})"
                subscription.save()
                
                logger.info(f"Calculated bill for {subscription.tenant.name}: ${bill_calculation['cost_breakdown']['total']}")
                
            except Exception as e:
                logger.error(f"Error calculating bill for subscription {subscription.id}: {str(e)}")
                continue
        
        logger.info("Completed upcoming bills calculation")
        return f"Processed {active_subscriptions.count()} subscriptions"
        
    except Exception as e:
        logger.error(f"Error in calculate_upcoming_bills task: {str(e)}")
        raise

@shared_task
def generate_renewal_invoices():
    """
    Generate renewal invoices for subscriptions expiring in 10 days
    This is the ONLY time renewals are allowed - when this invoice exists
    Runs daily to create renewal invoices 10 days before expiry
    """
    try:
        today = timezone.now().date()
        expiry_date = today + timedelta(days=10)
        
        # Find subscriptions expiring in exactly 10 days
        expiring_subscriptions = TenantSubscription.objects.filter(
            status='active',
            current_period_end__date=expiry_date
        ).select_related('tenant', 'plan')
        
        logger.info(f"Generating renewal invoices for {expiring_subscriptions.count()} subscriptions expiring in 10 days")
        
        generated_invoices = []
        
        for subscription in expiring_subscriptions:
            try:
                # Check if renewal invoice already exists
                existing_invoice = Invoice.objects.filter(
                    tenant=subscription.tenant,
                    subscription=subscription,
                    status='draft',
                    notes__icontains='Renewal invoice - 10 days before expiry'
                ).first()
                
                if existing_invoice:
                    logger.info(f"Renewal invoice already exists for {subscription.tenant.name}")
                    continue
                
                # Generate renewal invoice
                invoice_data = BillingService.generate_invoice(subscription, today)
                
                # Create renewal invoice with special identifier
                invoice = Invoice.objects.create(
                    invoice_number=f"INV-RENEWAL-{str(subscription.tenant.id)[:8]}-{today.strftime('%Y%m%d')}",
                    tenant=subscription.tenant,
                    subscription=subscription,
                    billing_date=today,
                    due_date=today + timedelta(days=30),  # 30 days payment terms
                    billing_period_start=subscription.current_period_end,
                    billing_period_end=subscription.current_period_end + timedelta(days=30),
                    subtotal=invoice_data['summary']['subtotal'],
                    discount_amount=invoice_data['summary']['discount'],
                    tax_amount=invoice_data['summary']['tax'],
                    total_amount=invoice_data['summary']['total'],
                    currency=invoice_data['currency'],
                    status='draft',
                    generated_by_task=True,
                    line_items_data={'line_items': invoice_data['line_items']},
                    notes=f"Renewal invoice - 10 days before expiry. Subscription expires on {subscription.current_period_end.date()}. Payment required to continue service."
                )
                
                generated_invoices.append({
                    'invoice_id': str(invoice.id),
                    'invoice_number': invoice.invoice_number,
                    'tenant_name': subscription.tenant.name,
                    'amount': str(invoice.total_amount),
                    'expiry_date': subscription.current_period_end.date(),
                    'days_to_expiry': 10
                })
                
                logger.info(f"Generated renewal invoice {invoice.invoice_number} for {subscription.tenant.name} (expires in 10 days)")
                
            except Exception as e:
                logger.error(f"Error generating renewal invoice for subscription {subscription.id}: {str(e)}")
                continue
        
        logger.info(f"Generated {len(generated_invoices)} renewal invoices")
        return {
            'total_generated': len(generated_invoices),
            'generated_invoices': generated_invoices
        }
        
    except Exception as e:
        logger.error(f"Error in generate_renewal_invoices task: {str(e)}")
        raise

@shared_task
def generate_monthly_invoices():
    """
    Generate invoices for all active subscriptions
    Runs monthly (typically on the 1st of each month)
    """
    try:
        today = timezone.now().date()
        active_subscriptions = TenantSubscription.objects.filter(
            status__in=['active', 'trial']
        ).select_related('tenant', 'plan')
        
        logger.info(f"Generating monthly invoices for {active_subscriptions.count()} subscriptions")
        
        generated_invoices = []
        
        for subscription in active_subscriptions:
            try:
                # Check if it's time to generate invoice (e.g., billing date is today or past due)
                billing_date = subscription.next_billing_date or subscription.current_period_end
                
                if billing_date.date() <= today:
                    # Generate invoice
                    invoice_data = BillingService.generate_invoice(subscription, billing_date.date())
                    
                    # Create Invoice record
                    invoice = Invoice.objects.create(
                        invoice_number=invoice_data['invoice_number'],
                        tenant=subscription.tenant,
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
                        status='draft',
                        generated_by_task=True,
                        line_items_data={'line_items': invoice_data['line_items']},
                        notes=f"Generated by automated billing task on {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}"
                    )
                    
                    generated_invoices.append({
                        'invoice_id': str(invoice.id),
                        'invoice_number': invoice.invoice_number,
                        'tenant_name': subscription.tenant.name,
                        'amount': str(invoice.total_amount),
                        'billing_date': invoice.billing_date,
                        'due_date': invoice.due_date
                    })
                    
                    # Update subscription with next billing date
                    subscription.next_billing_date = billing_date + timedelta(days=30)
                    subscription.save()
                    
                    logger.info(f"Generated invoice {invoice_data['invoice_number']} for {subscription.tenant.name}")
                
            except Exception as e:
                logger.error(f"Error generating invoice for subscription {subscription.id}: {str(e)}")
                continue
        
        logger.info(f"Generated {len(generated_invoices)} invoices")
        return f"Generated {len(generated_invoices)} invoices"
        
    except Exception as e:
        logger.error(f"Error in generate_monthly_invoices task: {str(e)}")
        raise

@shared_task
def check_expiring_subscriptions():
    """
    Check for subscriptions expiring in the next 10 days
    Runs daily to identify expiring subscriptions
    Also auto-expires trial subscriptions that have passed their end date
    """
    try:
        today = timezone.now().date()
        expiring_date = today + timedelta(days=10)
        
        expiring_subscriptions = TenantSubscription.objects.filter(
            status='active',
            current_period_end__date__lte=expiring_date,
            current_period_end__date__gt=today
        ).select_related('tenant', 'plan')
        
        logger.info(f"Found {expiring_subscriptions.count()} subscriptions expiring in next 10 days")
        
        expiring_list = []
        
        for subscription in expiring_subscriptions:
            days_to_expiry = (subscription.current_period_end.date() - today).days
            
            expiring_info = {
                'subscription_id': str(subscription.id),
                'tenant_name': subscription.tenant.name,
                'plan_name': subscription.plan.name,
                'expiry_date': subscription.current_period_end.date(),
                'days_to_expiry': days_to_expiry,
                'current_period_end': subscription.current_period_end,
                'next_billing_date': subscription.next_billing_date
            }
            
            expiring_list.append(expiring_info)
            
            # Log expiring subscription
            logger.warning(f"Subscription for {subscription.tenant.name} expires in {days_to_expiry} days")
        
        # Auto-expire trial subscriptions that have passed their end date
        expired_trials = TenantSubscription.objects.filter(
            status='trial',
            current_period_end__lt=timezone.now()
        )
        
        expired_count = expired_trials.count()
        if expired_count > 0:
            # Update status to expired
            expired_trials.update(status='expired')
            logger.info(f"Auto-expired {expired_count} trial subscriptions")
            
            # Log each expired trial
            for trial in expired_trials:
                logger.warning(f"Auto-expired trial subscription for {trial.tenant.name} (expired: {trial.current_period_end})")
        
        return {
            'total_expiring': len(expiring_list),
            'expiring_subscriptions': expiring_list,
            'auto_expired_trials': expired_count
        }
        
    except Exception as e:
        logger.error(f"Error in check_expiring_subscriptions task: {str(e)}")
        raise

@shared_task
def process_overdue_payments():
    """
    Process overdue payments and update subscription status
    Runs daily to handle overdue payments
    """
    try:
        today = timezone.now().date()
        
        # Find subscriptions with overdue payments
        overdue_subscriptions = TenantSubscription.objects.filter(
            status='active',
            next_billing_date__date__lt=today
        ).select_related('tenant', 'plan')
        
        logger.info(f"Found {overdue_subscriptions.count()} subscriptions with overdue payments")
        
        processed_count = 0
        
        for subscription in overdue_subscriptions:
            try:
                days_overdue = (today - subscription.next_billing_date.date()).days
                
                # Update subscription status based on overdue period
                if days_overdue > 30:
                    subscription.status = 'expired'
                    logger.warning(f"Subscription for {subscription.tenant.name} marked as expired (overdue {days_overdue} days)")
                elif days_overdue > 7:
                    subscription.status = 'past_due'
                    logger.warning(f"Subscription for {subscription.tenant.name} marked as past due (overdue {days_overdue} days)")
                
                subscription.save()
                processed_count += 1
                
            except Exception as e:
                logger.error(f"Error processing overdue payment for subscription {subscription.id}: {str(e)}")
                continue
        
        logger.info(f"Processed {processed_count} overdue subscriptions")
        return f"Processed {processed_count} overdue subscriptions"
        
    except Exception as e:
        logger.error(f"Error in process_overdue_payments task: {str(e)}")
        raise

@shared_task
def generate_billing_reports():
    """
    Generate billing reports for admin dashboard
    Runs weekly to provide billing analytics
    """
    try:
        # Get billing statistics
        total_subscriptions = TenantSubscription.objects.count()
        active_subscriptions = TenantSubscription.objects.filter(status='active').count()
        trial_subscriptions = TenantSubscription.objects.filter(status='trial').count()
        past_due_subscriptions = TenantSubscription.objects.filter(status='past_due').count()
        
        # Get payment statistics for current month
        current_month_start = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        monthly_payments = SubscriptionPayment.objects.filter(
            created_at__gte=current_month_start,
            status='completed'
        )
        
        total_monthly_revenue = sum(payment.amount for payment in monthly_payments)
        payment_methods = monthly_payments.values('payment_method').distinct()
        
        # Generate report
        report = {
            'generated_at': timezone.now(),
            'subscription_stats': {
                'total': total_subscriptions,
                'active': active_subscriptions,
                'trial': trial_subscriptions,
                'past_due': past_due_subscriptions
            },
            'revenue_stats': {
                'monthly_revenue': str(total_monthly_revenue),
                'monthly_payments': monthly_payments.count(),
                'payment_methods': list(payment_methods)
            },
            'period': {
                'month': current_month_start.strftime('%B %Y'),
                'start_date': current_month_start.date(),
                'end_date': timezone.now().date()
            }
        }
        
        logger.info(f"Generated billing report: ${total_monthly_revenue} revenue, {active_subscriptions} active subscriptions")
        return report
        
    except Exception as e:
        logger.error(f"Error in generate_billing_reports task: {str(e)}")
        raise

@shared_task
def cleanup_old_billing_data():
    """
    Clean up old billing data and payment records
    Runs monthly to maintain database performance
    """
    try:
        # Keep payment records for 2 years
        cutoff_date = timezone.now() - timedelta(days=730)
        
        old_payments = SubscriptionPayment.objects.filter(
            created_at__lt=cutoff_date,
            status__in=['completed', 'failed']
        )
        
        deleted_count = old_payments.count()
        old_payments.delete()
        
        logger.info(f"Cleaned up {deleted_count} old payment records")
        return f"Cleaned up {deleted_count} old payment records"
        
    except Exception as e:
        logger.error(f"Error in cleanup_old_billing_data task: {str(e)}")
        raise

@shared_task
def cleanup_expired_checkout_sessions():
    """
    Clean up expired checkout sessions
    Runs hourly to remove expired sessions
    """
    try:
        from core.services import CheckoutSessionService
        
        count = CheckoutSessionService.cleanup_expired_sessions()
        
        logger.info(f"Cleaned up {count} expired checkout sessions")
        return f"Cleaned up {count} expired checkout sessions"
        
    except Exception as e:
        logger.error(f"Error in cleanup_expired_checkout_sessions task: {str(e)}")
        raise
