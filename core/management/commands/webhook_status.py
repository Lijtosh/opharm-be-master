from django.core.management.base import BaseCommand, CommandError
from core.services import SubscriptionPaymentService, PaymentServiceError
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Get webhook status and settings from external payment service'

    def add_arguments(self, parser):
        parser.add_argument(
            '--detailed',
            action='store_true',
            help='Show detailed webhook information'
        )

    def handle(self, *args, **options):
        detailed = options.get('detailed', False)

        self.stdout.write(
            self.style.SUCCESS('Getting webhook status from external payment service...')
        )

        try:
            payment_service = SubscriptionPaymentService()

            # Get webhook status
            status_result = payment_service.get_webhook_status()
            
            self.stdout.write('\n' + '='*50)
            self.stdout.write('WEBHOOK STATUS')
            self.stdout.write('='*50)
            
            if status_result:
                status = status_result.get('status', 'unknown')
                webhook_enabled = status_result.get('webhook_enabled', False)
                webhook_url = status_result.get('webhook_url', 'Not configured')
                last_test = status_result.get('last_test', 'Never')
                health_status = status_result.get('health_status', 'unknown')

                # Status indicators
                status_color = self.style.SUCCESS if status == 'active' else self.style.ERROR
                enabled_color = self.style.SUCCESS if webhook_enabled else self.style.WARNING
                health_color = self.style.SUCCESS if health_status == 'healthy' else self.style.ERROR

                self.stdout.write(f'Status: {status_color(status)}')
                self.stdout.write(f'Enabled: {enabled_color(webhook_enabled)}')
                self.stdout.write(f'Health: {health_color(health_status)}')
                self.stdout.write(f'URL: {webhook_url}')
                self.stdout.write(f'Last Test: {last_test}')

                if detailed:
                    # Get detailed settings
                    try:
                        settings_result = payment_service.get_webhook_settings()
                        if settings_result:
                            self.stdout.write('\n' + '-'*30)
                            self.stdout.write('DETAILED SETTINGS')
                            self.stdout.write('-'*30)
                            
                            settings_data = settings_result.get('settings', {})
                            for key, value in settings_data.items():
                                if 'secret' in key.lower():
                                    value = '[HIDDEN]' if value else '[NOT SET]'
                                self.stdout.write(f'{key}: {value}')
                    except Exception as e:
                        self.stdout.write(
                            self.style.WARNING(f'Could not get detailed settings: {str(e)}')
                        )

            else:
                self.stdout.write(
                    self.style.ERROR('No webhook status information available')
                )

        except PaymentServiceError as e:
            raise CommandError(f'Payment service error: {str(e)}')
        except Exception as e:
            logger.error(f'Webhook status check failed: {e}')
            raise CommandError(f'Unexpected error: {str(e)}')
