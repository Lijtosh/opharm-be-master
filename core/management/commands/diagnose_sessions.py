from django.core.management.base import BaseCommand
from core.models import CheckoutSession

class Command(BaseCommand):
    help = 'Simple diagnostic command to understand checkout session data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            default=10,
            help='Limit number of sessions to show (default: 10)',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🔍 Diagnosing checkout sessions...')
        )
        
        try:
            # Get basic session info
            sessions = CheckoutSession.objects.all()
            total_sessions = sessions.count()
            
            self.stdout.write(f'📋 Total checkout sessions: {total_sessions}')
            
            if total_sessions == 0:
                self.stdout.write(
                    self.style.WARNING('⚠️  No checkout sessions found in database')
                )
                return
            
            # Show status breakdown
            self.stdout.write('\n📊 Status Breakdown:')
            status_counts = {}
            for session in sessions:
                status = session.status or 'null'
                status_counts[status] = status_counts.get(status, 0) + 1
            
            for status, count in status_counts.items():
                self.stdout.write(f'   {status}: {count}')
            
            # Show action type breakdown
            self.stdout.write('\n📊 Action Type Breakdown:')
            action_counts = {}
            for session in sessions:
                action = session.action_type or 'null'
                action_counts[action] = action_counts.get(action, 0) + 1
            
            for action, count in action_counts.items():
                self.stdout.write(f'   {action}: {count}')
            
            # Show payment method breakdown
            self.stdout.write('\n📊 Payment Method Breakdown:')
            method_counts = {}
            for session in sessions:
                method = session.payment_method or 'null'
                method_counts[method] = method_counts.get(method, 0) + 1
            
            for method, count in method_counts.items():
                self.stdout.write(f'   {method}: {count}')
            
            # Show sample sessions
            self.stdout.write(f'\n📋 Sample Sessions (showing {min(options["limit"], total_sessions)}):')
            for i, session in enumerate(sessions[:options['limit']]):
                self.stdout.write(f'\n   Session {i+1}: {session.checkout_session_id}')
                self.stdout.write(f'      Status: {session.status}')
                self.stdout.write(f'      Action: {session.action_type}')
                self.stdout.write(f'      Payment Method: {session.payment_method}')
                self.stdout.write(f'      Amount: {session.amount} {session.currency}')
                self.stdout.write(f'      Created: {session.created_at}')
                
                # Check for missing data
                issues = []
                if not session.action_type:
                    issues.append('No action_type')
                if not session.payment_method:
                    issues.append('No payment_method')
                if not session.external_reference and not session.payment_intent_id:
                    issues.append('No external reference')
                if session.action_type == 'upgrade' and not session.plan:
                    issues.append('Upgrade without plan')
                
                if issues:
                    self.stdout.write(f'      ⚠️  Issues: {", ".join(issues)}')
                else:
                    self.stdout.write(f'      ✅ No issues detected')
            
            # Summary
            self.stdout.write('\n' + '='*50)
            self.stdout.write('📋 Summary:')
            
            # Check for sessions that should be categorized
            completed_sessions = sessions.filter(status='completed').count()
            pending_sessions = sessions.filter(status='pending').count()
            upgrade_sessions = sessions.filter(action_type='upgrade').count()
            renewal_sessions = sessions.filter(action_type='renewal').count()
            
            self.stdout.write(f'   Completed sessions: {completed_sessions}')
            self.stdout.write(f'   Pending sessions: {pending_sessions}')
            self.stdout.write(f'   Upgrade sessions: {upgrade_sessions}')
            self.stdout.write(f'   Renewal sessions: {renewal_sessions}')
            
            # Expected categorization
            expected_completed_with_upgrade = 0
            expected_completed_without_upgrade = 0
            expected_pending = 0
            
            for session in sessions:
                if session.status == 'completed':
                    if session.action_type in ['upgrade', 'renewal']:
                        # This would need payment verification to determine
                        expected_completed_without_upgrade += 1
                elif session.status == 'pending':
                    if session.action_type in ['upgrade', 'renewal']:
                        expected_pending += 1
            
            self.stdout.write(f'\n🎯 Expected Categorization:')
            self.stdout.write(f'   Completed sessions (need verification): {expected_completed_without_upgrade}')
            self.stdout.write(f'   Pending sessions: {expected_pending}')
            self.stdout.write(f'   Other sessions: {total_sessions - expected_completed_without_upgrade - expected_pending}')
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error during diagnosis: {e}')
            )
            import traceback
            traceback.print_exc()
