from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import CheckoutSession
from tabulate import tabulate

class Command(BaseCommand):
    help = 'List pending checkout sessions with detailed information'

    def add_arguments(self, parser):
        parser.add_argument(
            '--tenant-id',
            type=str,
            help='Filter by specific tenant ID',
        )
        parser.add_argument(
            '--payment-method',
            type=str,
            choices=['mpesa', 'wallet', 'stripe', 'manual'],
            help='Filter by payment method',
        )
        parser.add_argument(
            '--action-type',
            type=str,
            choices=['upgrade', 'renewal'],
            help='Filter by action type',
        )
        parser.add_argument(
            '--expired-only',
            action='store_true',
            help='Show only expired sessions',
        )
        parser.add_argument(
            '--active-only',
            action='store_true',
            help='Show only active (non-expired) sessions',
        )
        parser.add_argument(
            '--format',
            type=str,
            choices=['table', 'json', 'csv'],
            default='table',
            help='Output format',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('📋 Listing pending checkout sessions...')
        )
        
        # Get pending sessions
        sessions = CheckoutSession.objects.filter(status='pending')
        
        # Apply filters
        if options['tenant_id']:
            sessions = sessions.filter(tenant_id=options['tenant_id'])
        
        if options['payment_method']:
            sessions = sessions.filter(payment_method=options['payment_method'])
        
        if options['action_type']:
            sessions = sessions.filter(action_type=options['action_type'])
        
        if options['expired_only']:
            sessions = sessions.filter(expires_at__lt=timezone.now())
        
        if options['active_only']:
            sessions = sessions.filter(expires_at__gte=timezone.now())
        
        sessions = sessions.order_by('created_at')
        
        if not sessions.exists():
            self.stdout.write(
                self.style.WARNING('⚠️  No pending checkout sessions found')
            )
            return
        
        self.stdout.write(
            self.style.SUCCESS(f'📋 Found {sessions.count()} pending checkout session(s)')
        )
        
        # Format output
        if options['format'] == 'table':
            self._output_table(sessions)
        elif options['format'] == 'json':
            self._output_json(sessions)
        elif options['format'] == 'csv':
            self._output_csv(sessions)

    def _output_table(self, sessions):
        """Output as formatted table"""
        headers = [
            'Session ID',
            'Tenant',
            'Action',
            'Plan',
            'Amount',
            'Payment Method',
            'Created',
            'Expires',
            'Expired',
            'Age (hours)'
        ]
        
        table_data = []
        for session in sessions:
            age_hours = (timezone.now() - session.created_at).total_seconds() / 3600
            
            table_data.append([
                session.checkout_session_id[:20] + '...' if len(session.checkout_session_id) > 20 else session.checkout_session_id,
                session.tenant.name[:20] + '...' if len(session.tenant.name) > 20 else session.tenant.name,
                session.action_type,
                session.plan.name if session.plan else 'None',
                f"{session.amount} {session.currency}",
                session.payment_method,
                session.created_at.strftime('%Y-%m-%d %H:%M'),
                session.expires_at.strftime('%Y-%m-%d %H:%M'),
                'Yes' if session.is_expired else 'No',
                f"{age_hours:.1f}"
            ])
        
        self.stdout.write('\n' + tabulate(table_data, headers=headers, tablefmt='grid'))
        
        # Summary statistics
        self._show_summary_statistics(sessions)

    def _output_json(self, sessions):
        """Output as JSON"""
        import json
        
        data = []
        for session in sessions:
            data.append({
                'session_id': session.checkout_session_id,
                'tenant': {
                    'id': str(session.tenant.id),
                    'name': session.tenant.name
                },
                'action_type': session.action_type,
                'plan': {
                    'id': str(session.plan.id) if session.plan else None,
                    'name': session.plan.name if session.plan else None
                },
                'amount': str(session.amount),
                'currency': session.currency,
                'payment_method': session.payment_method,
                'status': session.status,
                'created_at': session.created_at.isoformat(),
                'expires_at': session.expires_at.isoformat(),
                'is_expired': session.is_expired,
                'metadata': session.metadata
            })
        
        self.stdout.write(json.dumps(data, indent=2))

    def _output_csv(self, sessions):
        """Output as CSV"""
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write headers
        writer.writerow([
            'Session ID',
            'Tenant ID',
            'Tenant Name',
            'Action Type',
            'Plan ID',
            'Plan Name',
            'Amount',
            'Currency',
            'Payment Method',
            'Status',
            'Created At',
            'Expires At',
            'Is Expired',
            'Metadata'
        ])
        
        # Write data
        for session in sessions:
            writer.writerow([
                session.checkout_session_id,
                str(session.tenant.id),
                session.tenant.name,
                session.action_type,
                str(session.plan.id) if session.plan else '',
                session.plan.name if session.plan else '',
                session.amount,
                session.currency,
                session.payment_method,
                session.status,
                session.created_at.isoformat(),
                session.expires_at.isoformat(),
                session.is_expired,
                str(session.metadata) if session.metadata else ''
            ])
        
        self.stdout.write(output.getvalue())

    def _show_summary_statistics(self, sessions):
        """Show summary statistics"""
        self.stdout.write('\n📊 Summary Statistics:')
        self.stdout.write('=' * 30)
        
        # Count by action type
        upgrade_count = sessions.filter(action_type='upgrade').count()
        renewal_count = sessions.filter(action_type='renewal').count()
        
        self.stdout.write(f'🔄 Upgrades: {upgrade_count}')
        self.stdout.write(f'🔄 Renewals: {renewal_count}')
        
        # Count by payment method
        payment_methods = sessions.values_list('payment_method', flat=True).distinct()
        for method in payment_methods:
            count = sessions.filter(payment_method=method).count()
            self.stdout.write(f'💳 {method.title()}: {count}')
        
        # Count expired vs active
        expired_count = sessions.filter(expires_at__lt=timezone.now()).count()
        active_count = sessions.filter(expires_at__gte=timezone.now()).count()
        
        self.stdout.write(f'⏰ Expired: {expired_count}')
        self.stdout.write(f'⏰ Active: {active_count}')
        
        # Total amount
        total_amount = sum(session.amount for session in sessions)
        currency = sessions.first().currency if sessions.exists() else 'USD'
        self.stdout.write(f'💰 Total Amount: {total_amount} {currency}')
        
        # Oldest and newest
        oldest = sessions.order_by('created_at').first()
        newest = sessions.order_by('created_at').last()
        
        if oldest and newest:
            self.stdout.write(f'📅 Oldest: {oldest.created_at.strftime("%Y-%m-%d %H:%M")}')
            self.stdout.write(f'📅 Newest: {newest.created_at.strftime("%Y-%m-%d %H:%M")}')
