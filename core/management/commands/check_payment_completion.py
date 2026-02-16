from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.db import transaction
from core.models import CheckoutSession, TenantSubscription, SubscriptionPlan, SubscriptionPayment, Invoice
from core.services import CheckoutSessionService
from core.microservice_client import create_payment_service
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Check payment completion and upgrade users for pending checkout sessions'

    def add_arguments(self, parser):
        parser.add_argument(
            '--session-id',
            type=str,
            help='Specific checkout session ID to process',
        )
        parser.add_argument(
            '--tenant-id',
            type=str,
            help='Process all pending sessions for a specific tenant',
        )
        parser.add_argument(
            '--payment-method',
            type=str,
            choices=['mpesa', 'wallet', 'stripe', 'manual'],
            help='Process sessions for a specific payment method',
        )
        parser.add_argument(
            '--action-type',
            type=str,
            choices=['upgrade', 'renewal'],
            help='Process sessions for a specific action type',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be processed without making changes',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force completion even if payment status is not verified',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show detailed output',
        )

    def handle(self, *args, **options):
        self.verbose = options['verbose']
        self.dry_run = options['dry_run']
        self.force = options['force']
        
        self.stdout.write(
            self.style.SUCCESS('🔍 Starting payment completion check...')
        )
        
        # Get pending checkout sessions
        sessions = self._get_pending_sessions(options)
        
        if not sessions.exists():
            self.stdout.write(
                self.style.WARNING('⚠️  No pending checkout sessions found')
            )
            return
        
        self.stdout.write(
            self.style.SUCCESS(f'📋 Found {sessions.count()} pending checkout session(s)')
        )
        
        # Process each session
        processed_count = 0
        failed_count = 0
        
        for session in sessions:
            try:
                result = self._process_session(session)
                if result:
                    processed_count += 1
                else:
                    failed_count += 1
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'❌ Error processing session {session.checkout_session_id}: {e}')
                )
                failed_count += 1
        
        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write(
            self.style.SUCCESS(f'✅ Processing completed!')
        )
        self.stdout.write(f'📊 Processed: {processed_count}')
        self.stdout.write(f'❌ Failed: {failed_count}')
        self.stdout.write(f'📋 Total: {sessions.count()}')

    def _get_pending_sessions(self, options):
        """Get pending checkout sessions and completed sessions without upgrades based on options"""
        # Get pending sessions
        pending_sessions = CheckoutSession.objects.filter(status='pending')
        
        # Get completed sessions that might not have upgrades processed
        completed_sessions = CheckoutSession.objects.filter(status='completed')
        
        # Apply filters
        if options['session_id']:
            pending_sessions = pending_sessions.filter(checkout_session_id=options['session_id'])
            completed_sessions = completed_sessions.filter(checkout_session_id=options['session_id'])
        
        if options['tenant_id']:
            pending_sessions = pending_sessions.filter(tenant_id=options['tenant_id'])
            completed_sessions = completed_sessions.filter(tenant_id=options['tenant_id'])
        
        if options['payment_method']:
            pending_sessions = pending_sessions.filter(payment_method=options['payment_method'])
            completed_sessions = completed_sessions.filter(payment_method=options['payment_method'])
        
        if options['action_type']:
            pending_sessions = pending_sessions.filter(action_type=options['action_type'])
            completed_sessions = completed_sessions.filter(action_type=options['action_type'])
        
        # Check completed sessions for missing upgrades
        sessions_to_process = list(pending_sessions)
        
        for session in completed_sessions:
            if not self._check_upgrade_status(session):
                sessions_to_process.append(session)
                if self.verbose:
                    self.stdout.write(f'⚠️  Found completed session without upgrade: {session.checkout_session_id}')
        
        return sessions_to_process

    def _process_session(self, session):
        """Process a single checkout session"""
        self.stdout.write(f'\n🔍 Processing session: {session.checkout_session_id}')
        self.stdout.write(f'   Tenant: {session.tenant.name}')
        self.stdout.write(f'   Action: {session.action_type}')
        self.stdout.write(f'   Payment Method: {session.payment_method}')
        self.stdout.write(f'   Amount: {session.amount} {session.currency}')
        
        # Check if session is expired
        if session.is_expired:
            self.stdout.write(
                self.style.WARNING(f'⚠️  Session expired at {session.expires_at}')
            )
            if not self.force:
                return False
        
        # Verify payment status
        payment_verified = self._verify_payment_status(session)
        
        if not payment_verified and not self.force:
            self.stdout.write(
                self.style.ERROR(f'❌ Payment not verified for session {session.checkout_session_id}')
            )
            return False
        
        if self.dry_run:
            self.stdout.write(
                self.style.WARNING(f'🔍 DRY RUN: Would complete session {session.checkout_session_id}')
            )
            return True
        
        # Complete the session
        try:
            with transaction.atomic():
                # Mark session as completed (this triggers the signal)
                session.mark_as_completed("manual_completion")
                
                # Refresh subscription to get updated info
                subscription = session.subscription
                subscription.refresh_from_db()
                
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Session completed successfully!')
                )
                self.stdout.write(f'   New Plan: {subscription.plan.name}')
                self.stdout.write(f'   Status: {subscription.status}')
                self.stdout.write(f'   Next Billing: {subscription.next_billing_date}')
                
                # Check for payment record
                payment = SubscriptionPayment.objects.filter(
                    tenant=session.tenant,
                    subscription=subscription,
                    external_reference="manual_completion"
                ).first()
                
                if payment:
                    self.stdout.write(f'   Payment Record: {payment.id} (${payment.amount})')
                
                # Check for invoice
                invoice = Invoice.objects.filter(
                    tenant=session.tenant,
                    subscription=subscription,
                    notes__contains=session.checkout_session_id
                ).first()
                
                if invoice:
                    self.stdout.write(f'   Invoice: {invoice.invoice_number} (${invoice.total_amount})')
                
                return True
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error completing session: {e}')
            )
            return False

    def _verify_payment_status(self, session):
        """Verify payment status with microservice"""
        try:
            # For manual payments, assume verified
            if session.payment_method == 'manual':
                self.stdout.write(f'   ✅ Manual payment - assuming verified')
                return True
            
            # For async payments, check with microservice
            if session.payment_method in ['mpesa', 'wallet']:
                # Get transaction ID from session metadata
                transaction_id = session.metadata.get('transaction_id') if session.metadata else None
                
                if not transaction_id:
                    self.stdout.write(
                        self.style.WARNING(f'⚠️  No transaction ID found in session metadata')
                    )
                    return False
                
                self.stdout.write(f'   🔍 Checking payment status for transaction: {transaction_id}')
                
                # Check with microservice
                payment_service = create_payment_service()
                status_result = payment_service.client.get_transaction_status(transaction_id)
                
                if self.verbose:
                    self.stdout.write(f'   📊 Microservice response: {status_result}')
                
                # Check if payment was successful
                payment_status = status_result.get('data', {}).get('status', 'unknown')
                
                if payment_status in ['completed', 'success', 'paid']:
                    self.stdout.write(
                        self.style.SUCCESS(f'   ✅ Payment verified - Status: {payment_status}')
                    )
                    return True
                else:
                    self.stdout.write(
                        self.style.WARNING(f'   ⏳ Payment still pending - Status: {payment_status}')
                    )
                    return False
            
            # For other payment methods, assume verified
            self.stdout.write(f'   ✅ {session.payment_method} payment - assuming verified')
            return True
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'   ❌ Error checking payment status: {e}')
            )
            return False

    def _check_upgrade_status(self, session):
        """Check if upgrade was actually processed"""
        try:
            # Check if subscription was updated
            subscription = session.subscription
            subscription.refresh_from_db()
            
            # For upgrades, check if plan was changed
            if session.action_type == 'upgrade' and session.plan:
                if subscription.plan == session.plan:
                    # Check if payment record exists
                    payment = SubscriptionPayment.objects.filter(
                        tenant=session.tenant,
                        subscription=subscription,
                        external_reference=session.external_reference or session.payment_intent_id
                    ).first()
                    
                    # Check if invoice exists
                    invoice = Invoice.objects.filter(
                        tenant=session.tenant,
                        subscription=subscription,
                        notes__contains=session.checkout_session_id
                    ).first()
                    
                    return payment is not None and invoice is not None
            
            # For renewals, check if billing period was updated
            elif session.action_type == 'renewal':
                payment = SubscriptionPayment.objects.filter(
                    tenant=session.tenant,
                    subscription=subscription,
                    external_reference=session.external_reference or session.payment_intent_id
                ).first()
                
                invoice = Invoice.objects.filter(
                    tenant=session.tenant,
                    subscription=subscription,
                    notes__contains=session.checkout_session_id
                ).first()
                
                return payment is not None and invoice is not None
            
            return False
            
        except Exception as e:
            if self.verbose:
                self.stdout.write(f'   ❌ Error checking upgrade status: {e}')
            return False

    def _show_session_details(self, session):
        """Show detailed information about a session"""
        if not self.verbose:
            return
        
        self.stdout.write(f'\n📋 Session Details:')
        self.stdout.write(f'   ID: {session.checkout_session_id}')
        self.stdout.write(f'   Tenant: {session.tenant.name}')
        self.stdout.write(f'   Subscription: {session.subscription.id}')
        self.stdout.write(f'   Action: {session.action_type}')
        self.stdout.write(f'   Plan: {session.plan.name if session.plan else "None"}')
        self.stdout.write(f'   Amount: {session.amount} {session.currency}')
        self.stdout.write(f'   Payment Method: {session.payment_method}')
        self.stdout.write(f'   Status: {session.status}')
        self.stdout.write(f'   Created: {session.created_at}')
        self.stdout.write(f'   Expires: {session.expires_at}')
        self.stdout.write(f'   Expired: {session.is_expired}')
        
        if session.metadata:
            self.stdout.write(f'   Metadata: {session.metadata}')
