from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from django.db import transaction
from core.models import CheckoutSession, TenantSubscription, SubscriptionPayment, Invoice
from core.services import CheckoutSessionService
from core.microservice_client import create_payment_service
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Check for completed payments that haven\'t been upgraded and fix them'

    def add_arguments(self, parser):
        parser.add_argument(
            '--session-id',
            type=str,
            help='Specific checkout session ID to check',
        )
        parser.add_argument(
            '--tenant-id',
            type=str,
            help='Check all sessions for a specific tenant',
        )
        parser.add_argument(
            '--payment-method',
            type=str,
            choices=['mpesa', 'wallet', 'stripe', 'manual'],
            help='Check sessions for a specific payment method',
        )
        parser.add_argument(
            '--action-type',
            type=str,
            choices=['upgrade', 'renewal'],
            help='Check sessions for a specific action type',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be fixed without making changes',
        )
        parser.add_argument(
            '--fix',
            action='store_true',
            help='Automatically fix completed payments that haven\'t been upgraded',
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show detailed output',
        )

    def handle(self, *args, **options):
        self.verbose = options['verbose']
        self.dry_run = options['dry_run']
        self.fix = options['fix']
        
        self.stdout.write(
            self.style.SUCCESS('🔍 Checking for completed payments without upgrades...')
        )
        
        # Get checkout sessions to check
        sessions = self._get_sessions_to_check(options)
        
        if not sessions.exists():
            self.stdout.write(
                self.style.WARNING('⚠️  No checkout sessions found to check')
            )
            return
        
        self.stdout.write(
            self.style.SUCCESS(f'📋 Found {sessions.count()} checkout session(s) to check')
        )
        
        # Check each session
        completed_without_upgrade = []
        completed_with_upgrade = []
        pending_sessions = []
        other_sessions = []
        
        for session in sessions:
            result = self._check_session_status(session)
            if result['status'] == 'completed_without_upgrade':
                completed_without_upgrade.append(session)
            elif result['status'] == 'completed_with_upgrade':
                completed_with_upgrade.append(session)
            elif result['status'] == 'pending':
                pending_sessions.append(session)
            else:
                other_sessions.append(session)
        
        # Summary
        self.stdout.write('\n' + '='*60)
        self.stdout.write(
            self.style.SUCCESS(f'📊 Check Results Summary:')
        )
        self.stdout.write(f'✅ Completed with upgrade: {len(completed_with_upgrade)}')
        self.stdout.write(f'⚠️  Completed without upgrade: {len(completed_without_upgrade)}')
        self.stdout.write(f'⏳ Still pending: {len(pending_sessions)}')
        self.stdout.write(f'❓ Other statuses: {len(other_sessions)}')
        self.stdout.write(f'📋 Total checked: {sessions.count()}')
        
        # Show breakdown of other sessions
        if other_sessions:
            self.stdout.write('\n' + '='*60)
            self.stdout.write(
                self.style.WARNING(f'❓ OTHER SESSIONS ({len(other_sessions)}):')
            )
            
            status_counts = {}
            for session in other_sessions:
                status = session.status
                status_counts[status] = status_counts.get(status, 0) + 1
            
            for status, count in status_counts.items():
                self.stdout.write(f'   {status}: {count}')
            
            # Show first few other sessions for debugging
            for session in other_sessions[:3]:
                self.stdout.write(f'\n   Session: {session.checkout_session_id}')
                self.stdout.write(f'      Status: {session.status}')
                self.stdout.write(f'      Action: {session.action_type}')
                self.stdout.write(f'      Payment Method: {session.payment_method}')
                self.stdout.write(f'      Amount: {session.amount} {session.currency}')
        
        # Show completed without upgrade details
        if completed_without_upgrade:
            self.stdout.write('\n' + '='*60)
            self.stdout.write(
                self.style.WARNING(f'⚠️  COMPLETED PAYMENTS WITHOUT UPGRADE ({len(completed_without_upgrade)}):')
            )
            
            for session in completed_without_upgrade:
                self._show_session_issue(session)
                
                if self.fix and not self.dry_run:
                    self._fix_session(session)
        
        # Show pending sessions that might be ready
        if pending_sessions:
            self.stdout.write('\n' + '='*60)
            self.stdout.write(
                self.style.SUCCESS(f'⏳ PENDING SESSIONS ({len(pending_sessions)}):')
            )
            
            for session in pending_sessions:
                self._check_pending_session(session)

    def _get_sessions_to_check(self, options):
        """Get checkout sessions to check based on options"""
        sessions = CheckoutSession.objects.all()
        
        if options['session_id']:
            sessions = sessions.filter(checkout_session_id=options['session_id'])
        
        if options['tenant_id']:
            sessions = sessions.filter(tenant_id=options['tenant_id'])
        
        if options['payment_method']:
            sessions = sessions.filter(payment_method=options['payment_method'])
        
        if options['action_type']:
            sessions = sessions.filter(action_type=options['action_type'])
        
        return sessions.order_by('-created_at')

    def _check_session_status(self, session):
        """Check the status of a checkout session"""
        result = {
            'session_id': session.checkout_session_id,
            'status': 'unknown',
            'payment_verified': False,
            'upgrade_done': False,
            'issues': []
        }
        
        # Check if payment is verified
        payment_verified = self._verify_payment_status(session)
        result['payment_verified'] = payment_verified
        
        # Check if upgrade was done
        upgrade_done = self._check_upgrade_status(session)
        result['upgrade_done'] = upgrade_done
        
        # Determine overall status
        if session.status == 'completed':
            if payment_verified and upgrade_done:
                result['status'] = 'completed_with_upgrade'
            elif payment_verified and not upgrade_done:
                result['status'] = 'completed_without_upgrade'
                result['issues'].append('Payment completed but upgrade not processed')
            else:
                result['status'] = 'completed_without_upgrade'
                result['issues'].append('Session marked completed but payment not verified')
        elif session.status == 'pending':
            if payment_verified:
                result['status'] = 'pending'
                result['issues'].append('Payment verified but session still pending')
            else:
                result['status'] = 'pending'
        else:
            result['status'] = 'other'
            result['issues'].append(f'Session in unexpected status: {session.status}')
        
        return result

    def _verify_payment_status(self, session):
        """Verify if payment is actually completed using payment gateway microservice"""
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
                if self.verbose:
                    self.stdout.write(
                        self.style.WARNING(f'   ⚠️  No transaction ID found in session metadata or references')
                    )
                return False
            
            if self.verbose:
                self.stdout.write(f'   🔍 Checking payment status with payment gateway - Transaction ID: {transaction_id}')
            
            # Check with payment gateway microservice (same as check_payment_status endpoint)
            try:
                from core.microservice_client import create_payment_service
                payment_service = create_payment_service()
                
                status_result = payment_service.client.get_transaction_status(transaction_id)
                
                if self.verbose:
                    self.stdout.write(f'   📊 Payment gateway response: {status_result}')
                
                # Extract payment status (same logic as check_payment_status)
                payment_status = status_result.get('data', {}).get('status', 'unknown')
                
                # Determine if payment was successful (same logic as check_payment_status)
                is_successful = payment_status in ['completed', 'success', 'paid']
                
                if is_successful:
                    if self.verbose:
                        self.stdout.write(
                            self.style.SUCCESS(f'   ✅ Payment verified via payment gateway - Status: {payment_status}')
                        )
                    return True
                else:
                    if self.verbose:
                        self.stdout.write(
                            self.style.WARNING(f'   ⏳ Payment still pending - Status: {payment_status}')
                        )
                    return False
                
            except Exception as e:
                if self.verbose:
                    self.stdout.write(
                        self.style.ERROR(f'   ❌ Error checking payment status with payment gateway: {e}')
                    )
                return False
            
        except Exception as e:
            if self.verbose:
                self.stdout.write(
                    self.style.ERROR(f'   ❌ Error in payment verification: {e}')
                )
            return False

    def _check_upgrade_status(self, session):
        """Check if upgrade was actually processed"""
        try:
            # First check if signal has processed this session
            signal_status = session.get_signal_processing_status()
            
            if signal_status['processed']:
                # Signal has processed it, now verify the results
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
            
            elif signal_status['error']:
                # Signal failed to process
                if self.verbose:
                    self.stdout.write(f'   ❌ Signal processing failed: {signal_status["error"]}')
                return False
            
            else:
                # Signal hasn't processed yet
                if self.verbose:
                    self.stdout.write(f'   ⏳ Signal not yet processed')
                return False
            
            return False
            
        except Exception as e:
            if self.verbose:
                self.stdout.write(f'   ❌ Error checking upgrade status: {e}')
            return False

    def _show_session_issue(self, session):
        """Show details about a session with issues"""
        self.stdout.write(f'\n🔍 Session: {session.checkout_session_id}')
        self.stdout.write(f'   Tenant: {session.tenant.name}')
        self.stdout.write(f'   Action: {session.action_type}')
        self.stdout.write(f'   Payment Method: {session.payment_method}')
        self.stdout.write(f'   Amount: {session.amount} {session.currency}')
        self.stdout.write(f'   Status: {session.status}')
        self.stdout.write(f'   Created: {session.created_at}')
        
        # Check payment status
        payment_verified = self._verify_payment_status(session)
        self.stdout.write(f'   Payment Verified: {"✅" if payment_verified else "❌"}')
        
        # Check upgrade status
        upgrade_done = self._check_upgrade_status(session)
        self.stdout.write(f'   Upgrade Done: {"✅" if upgrade_done else "❌"}')
        
        # Show current subscription state
        subscription = session.subscription
        subscription.refresh_from_db()
        self.stdout.write(f'   Current Plan: {subscription.plan.name}')
        self.stdout.write(f'   Target Plan: {session.plan.name if session.plan else "None"}')
        
        # Show payment records
        payments = SubscriptionPayment.objects.filter(
            tenant=session.tenant,
            subscription=subscription,
            external_reference=session.external_reference or session.payment_intent_id
        )
        self.stdout.write(f'   Payment Records: {payments.count()}')
        
        # Show invoices
        invoices = Invoice.objects.filter(
            tenant=session.tenant,
            subscription=subscription,
            notes__contains=session.checkout_session_id
        )
        self.stdout.write(f'   Invoices: {invoices.count()}')

    def _fix_session(self, session):
        """Fix a session that has completed payment but no upgrade"""
        self.stdout.write(f'\n🔧 Fixing session: {session.checkout_session_id}')
        
        try:
            with transaction.atomic():
                # Mark session as completed to trigger signal
                if session.status != 'completed':
                    session.mark_as_completed(session.external_reference or session.payment_intent_id)
                
                # Refresh subscription to get updated info
                subscription = session.subscription
                subscription.refresh_from_db()
                
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Session fixed successfully!')
                )
                self.stdout.write(f'   New Plan: {subscription.plan.name}')
                self.stdout.write(f'   Status: {subscription.status}')
                
                # Check for payment record
                payment = SubscriptionPayment.objects.filter(
                    tenant=session.tenant,
                    subscription=subscription,
                    external_reference=session.external_reference or session.payment_intent_id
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
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error fixing session: {e}')
            )

    def _check_pending_session(self, session):
        """Check a pending session to see if it's ready for completion"""
        self.stdout.write(f'\n⏳ Pending Session: {session.checkout_session_id}')
        self.stdout.write(f'   Tenant: {session.tenant.name}')
        self.stdout.write(f'   Action: {session.action_type}')
        self.stdout.write(f'   Payment Method: {session.payment_method}')
        
        # Check if payment is actually completed
        payment_verified = self._verify_payment_status(session)
        self.stdout.write(f'   Payment Verified: {"✅" if payment_verified else "❌"}')
        
        if payment_verified:
            self.stdout.write(
                self.style.WARNING(f'   ⚠️  Payment verified but session still pending!')
            )
            if self.fix and not self.dry_run:
                self._fix_session(session)
