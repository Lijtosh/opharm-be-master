from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import CheckoutSession, TenantSubscription, SubscriptionPayment, Invoice
from core.microservice_client import create_payment_service
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Debug checkout sessions to understand their status and categorization'

    def add_arguments(self, parser):
        parser.add_argument(
            '--session-id',
            type=str,
            help='Specific checkout session ID to debug',
        )
        parser.add_argument(
            '--tenant-id',
            type=str,
            help='Debug all sessions for a specific tenant',
        )
        parser.add_argument(
            '--payment-method',
            type=str,
            choices=['mpesa', 'wallet', 'stripe', 'manual'],
            help='Debug sessions for a specific payment method',
        )
        parser.add_argument(
            '--action-type',
            type=str,
            choices=['upgrade', 'renewal'],
            help='Debug sessions for a specific action type',
        )
        parser.add_argument(
            '--status',
            type=str,
            choices=['pending', 'processing', 'completed', 'failed', 'expired', 'canceled'],
            help='Debug sessions with specific status',
        )
        parser.add_argument(
            '--limit',
            type=int,
            default=10,
            help='Limit number of sessions to debug (default: 10)',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🔍 Debugging checkout sessions...')
        )
        
        # Get sessions to debug
        sessions = self._get_sessions_to_debug(options)
        
        if not sessions.exists():
            self.stdout.write(
                self.style.WARNING('⚠️  No checkout sessions found to debug')
            )
            return
        
        self.stdout.write(
            self.style.SUCCESS(f'📋 Found {sessions.count()} checkout session(s) to debug')
        )
        
        # Debug each session
        for i, session in enumerate(sessions[:options['limit']]):
            self.stdout.write(f'\n{"="*80}')
            self.stdout.write(f'🔍 Session {i+1}: {session.checkout_session_id}')
            self.stdout.write(f'{"="*80}')
            
            self._debug_session(session)

    def _get_sessions_to_debug(self, options):
        """Get checkout sessions to debug based on options"""
        sessions = CheckoutSession.objects.all()
        
        if options['session_id']:
            sessions = sessions.filter(checkout_session_id=options['session_id'])
        
        if options['tenant_id']:
            sessions = sessions.filter(tenant_id=options['tenant_id'])
        
        if options['payment_method']:
            sessions = sessions.filter(payment_method=options['payment_method'])
        
        if options['action_type']:
            sessions = sessions.filter(action_type=options['action_type'])
        
        if options['status']:
            sessions = sessions.filter(status=options['status'])
        
        return sessions.order_by('-created_at')

    def _debug_session(self, session):
        """Debug a single checkout session"""
        
        # Basic session info
        self.stdout.write(f'\n📋 Basic Information:')
        self.stdout.write(f'   Session ID: {session.checkout_session_id}')
        self.stdout.write(f'   Status: {session.status}')
        self.stdout.write(f'   Action Type: {session.action_type}')
        self.stdout.write(f'   Payment Method: {session.payment_method}')
        self.stdout.write(f'   Amount: {session.amount} {session.currency}')
        self.stdout.write(f'   Created: {session.created_at}')
        self.stdout.write(f'   Updated: {session.updated_at}')
        self.stdout.write(f'   Expires: {session.expires_at}')
        self.stdout.write(f'   Is Expired: {session.is_expired}')
        
        # Tenant and subscription info
        self.stdout.write(f'\n🏢 Tenant & Subscription:')
        self.stdout.write(f'   Tenant: {session.tenant.name} ({session.tenant.id})')
        self.stdout.write(f'   Subscription ID: {session.subscription.id}')
        self.stdout.write(f'   Current Plan: {session.subscription.plan.name}')
        self.stdout.write(f'   Target Plan: {session.plan.name if session.plan else "None"}')
        self.stdout.write(f'   Subscription Status: {session.subscription.status}')
        
        # Payment verification
        self.stdout.write(f'\n💳 Payment Verification:')
        payment_verified = self._verify_payment_status_debug(session)
        self.stdout.write(f'   Payment Verified: {"✅" if payment_verified else "❌"}')
        
        # Signal processing status
        self.stdout.write(f'\n🎯 Signal Processing Status:')
        signal_status = session.get_signal_processing_status()
        self.stdout.write(f'   Signal Processed: {"✅" if signal_status["processed"] else "❌"}')
        if signal_status["processed"]:
            self.stdout.write(f'   Processed At: {signal_status["processed_at"]}')
        if signal_status["error"]:
            self.stdout.write(f'   Signal Error: {signal_status["error"]}')
            self.stdout.write(f'   Error At: {signal_status["error_at"]}')
        
        # Upgrade verification
        self.stdout.write(f'\n🔄 Upgrade Verification:')
        upgrade_done = self._check_upgrade_status_debug(session)
        self.stdout.write(f'   Upgrade Done: {"✅" if upgrade_done else "❌"}')
        
        # Payment records
        self.stdout.write(f'\n📄 Payment Records:')
        payments = SubscriptionPayment.objects.filter(
            tenant=session.tenant,
            subscription=session.subscription
        )
        self.stdout.write(f'   Total Payment Records: {payments.count()}')
        
        # Check for matching payment record
        matching_payment = None
        if session.external_reference:
            matching_payment = payments.filter(external_reference=session.external_reference).first()
        if session.payment_intent_id and not matching_payment:
            matching_payment = payments.filter(external_reference=session.payment_intent_id).first()
        
        if matching_payment:
            self.stdout.write(f'   ✅ Matching Payment Record: {matching_payment.id}')
            self.stdout.write(f'      Amount: {matching_payment.amount}')
            self.stdout.write(f'      Status: {matching_payment.status}')
            self.stdout.write(f'      External Reference: {matching_payment.external_reference}')
        else:
            self.stdout.write(f'   ❌ No matching payment record found')
            self.stdout.write(f'      Session External Reference: {session.external_reference}')
            self.stdout.write(f'      Session Payment Intent ID: {session.payment_intent_id}')
        
        # Invoices
        self.stdout.write(f'\n🧾 Invoices:')
        invoices = Invoice.objects.filter(
            tenant=session.tenant,
            subscription=session.subscription
        )
        self.stdout.write(f'   Total Invoices: {invoices.count()}')
        
        # Check for matching invoice
        matching_invoice = invoices.filter(notes__contains=session.checkout_session_id).first()
        if matching_invoice:
            self.stdout.write(f'   ✅ Matching Invoice: {matching_invoice.invoice_number}')
            self.stdout.write(f'      Status: {matching_invoice.status}')
            self.stdout.write(f'      Amount: {matching_invoice.total_amount}')
        else:
            self.stdout.write(f'   ❌ No matching invoice found')
        
        # Metadata
        if session.metadata:
            self.stdout.write(f'\n📊 Metadata:')
            for key, value in session.metadata.items():
                self.stdout.write(f'   {key}: {value}')
        
        # Categorization
        self.stdout.write(f'\n🏷️  Categorization:')
        category = self._categorize_session(session, payment_verified, upgrade_done)
        self.stdout.write(f'   Category: {category}')
        
        # Issues
        issues = self._identify_issues(session, payment_verified, upgrade_done)
        if issues:
            self.stdout.write(f'\n⚠️  Issues Identified:')
            for issue in issues:
                self.stdout.write(f'   - {issue}')
        else:
            self.stdout.write(f'\n✅ No issues identified')

    def _verify_payment_status_debug(self, session):
        """Debug payment status verification using payment gateway microservice"""
        try:
            # For manual payments, check if we have a payment record
            if session.payment_method == 'manual':
                payment = SubscriptionPayment.objects.filter(
                    tenant=session.tenant,
                    subscription=session.subscription,
                    external_reference=session.external_reference or session.payment_intent_id
                ).first()
                return payment is not None and payment.status == 'completed'
            
            # For all other payment methods, check with payment gateway microservice
            # Get transaction ID from session metadata
            transaction_id = None
            
            # Try different sources for transaction ID
            if session.metadata:
                # Check payment_gateway_data first (from payment processing)
                payment_gateway_data = session.metadata.get('payment_gateway_data', {})
                transaction_id = payment_gateway_data.get('transaction_id')
                
                # Fallback to direct transaction_id in metadata
                if not transaction_id:
                    transaction_id = session.metadata.get('transaction_id')
            
            # If still no transaction ID, try external_reference or payment_intent_id
            if not transaction_id:
                transaction_id = session.external_reference or session.payment_intent_id
            
            if not transaction_id:
                self.stdout.write(f'      ⚠️  No transaction ID found in session metadata or references')
                return False
            
            self.stdout.write(f'      🔍 Checking payment status with payment gateway - Transaction ID: {transaction_id}')
            
            # Check with payment gateway microservice (same as check_payment_status endpoint)
            try:
                from core.microservice_client import create_payment_service
                payment_service = create_payment_service()
                
                status_result = payment_service.client.get_transaction_status(transaction_id)
                
                payment_status = status_result.get('data', {}).get('status', 'unknown')
                self.stdout.write(f'      📊 Payment gateway status: {payment_status}')
                
                # Determine if payment was successful (same logic as check_payment_status)
                is_successful = payment_status in ['completed', 'success', 'paid']
                
                if is_successful:
                    self.stdout.write(f'      ✅ Payment verified via payment gateway - Status: {payment_status}')
                else:
                    self.stdout.write(f'      ⏳ Payment still pending - Status: {payment_status}')
                
                return is_successful
                
            except Exception as e:
                self.stdout.write(f'      ❌ Error checking payment status with payment gateway: {e}')
                return False
            
        except Exception as e:
            self.stdout.write(f'      ❌ Error in payment verification: {e}')
            return False

    def _check_upgrade_status_debug(self, session):
        """Debug upgrade status verification"""
        try:
            # Check if subscription was updated
            subscription = session.subscription
            subscription.refresh_from_db()
            
            # For upgrades, check if plan was changed
            if session.action_type == 'upgrade' and session.plan:
                plan_changed = subscription.plan == session.plan
                self.stdout.write(f'      Plan Changed: {"✅" if plan_changed else "❌"}')
                self.stdout.write(f'      Current Plan: {subscription.plan.name}')
                self.stdout.write(f'      Target Plan: {session.plan.name}')
                
                # Check if payment record exists
                payment = SubscriptionPayment.objects.filter(
                    tenant=session.tenant,
                    subscription=subscription,
                    external_reference=session.external_reference or session.payment_intent_id
                ).first()
                
                payment_exists = payment is not None
                self.stdout.write(f'      Payment Record Exists: {"✅" if payment_exists else "❌"}')
                
                # Check if invoice exists
                invoice = Invoice.objects.filter(
                    tenant=session.tenant,
                    subscription=subscription,
                    notes__contains=session.checkout_session_id
                ).first()
                
                invoice_exists = invoice is not None
                self.stdout.write(f'      Invoice Exists: {"✅" if invoice_exists else "❌"}')
                
                return plan_changed and payment_exists and invoice_exists
            
            # For renewals, check if billing period was updated
            elif session.action_type == 'renewal':
                payment = SubscriptionPayment.objects.filter(
                    tenant=session.tenant,
                    subscription=subscription,
                    external_reference=session.external_reference or session.payment_intent_id
                ).first()
                
                payment_exists = payment is not None
                self.stdout.write(f'      Payment Record Exists: {"✅" if payment_exists else "❌"}')
                
                invoice = Invoice.objects.filter(
                    tenant=session.tenant,
                    subscription=subscription,
                    notes__contains=session.checkout_session_id
                ).first()
                
                invoice_exists = invoice is not None
                self.stdout.write(f'      Invoice Exists: {"✅" if invoice_exists else "❌"}')
                
                return payment_exists and invoice_exists
            
            return False
            
        except Exception as e:
            self.stdout.write(f'      ❌ Error checking upgrade status: {e}')
            return False

    def _categorize_session(self, session, payment_verified, upgrade_done):
        """Categorize session based on status and verification"""
        if session.status == 'completed':
            if payment_verified and upgrade_done:
                return '✅ Completed with upgrade'
            elif payment_verified and not upgrade_done:
                return '⚠️ Completed without upgrade'
            else:
                return '❌ Completed but payment not verified'
        elif session.status == 'pending':
            if payment_verified:
                return '⏳ Pending but payment verified'
            else:
                return '⏳ Still pending'
        elif session.status == 'failed':
            return '❌ Failed'
        elif session.status == 'expired':
            return '⏰ Expired'
        elif session.status == 'canceled':
            return '🚫 Canceled'
        else:
            return f'❓ Unknown status: {session.status}'

    def _identify_issues(self, session, payment_verified, upgrade_done):
        """Identify issues with the session"""
        issues = []
        
        if session.status == 'completed':
            if not payment_verified:
                issues.append('Session marked completed but payment not verified')
            if not upgrade_done:
                issues.append('Payment completed but upgrade not processed')
        elif session.status == 'pending':
            if payment_verified:
                issues.append('Payment verified but session still pending')
        
        # Check for missing data
        if not session.plan and session.action_type == 'upgrade':
            issues.append('Upgrade action but no target plan specified')
        
        if not session.external_reference and not session.payment_intent_id:
            issues.append('No external reference or payment intent ID')
        
        return issues
