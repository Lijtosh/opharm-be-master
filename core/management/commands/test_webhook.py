from django.core.management.base import BaseCommand, CommandError
from core.services import SubscriptionPaymentService, PaymentServiceError
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Test webhook configuration with external payment service'

    def add_arguments(self, parser):
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show verbose output including request/response details'
        )

    def handle(self, *args, **options):
        verbose = options.get('verbose', False)

        self.stdout.write(
            self.style.SUCCESS('Testing webhook configuration with external payment service...')
        )

        try:
            payment_service = SubscriptionPaymentService()

            # Test webhook
            test_result = payment_service.test_webhook()
            
            self.stdout.write('\n' + '='*50)
            self.stdout.write('WEBHOOK TEST RESULTS')
            self.stdout.write('='*50)
            
            if test_result.get('status') == 'success':
                test_data = test_result.get('test_result', {})
                
                if test_data.get('success'):
                    self.stdout.write(
                        self.style.SUCCESS('✓ Webhook test PASSED!')
                    )
                    
                    webhook_url = test_data.get('webhook_url', 'Unknown')
                    status_code = test_data.get('status_code', 'Unknown')
                    response = test_data.get('response', 'No response')
                    
                    self.stdout.write(f'Webhook URL: {webhook_url}')
                    self.stdout.write(f'Status Code: {status_code}')
                    self.stdout.write(f'Response: {response}')
                    
                    if verbose:
                        self.stdout.write('\nDetailed Information:')
                        for key, value in test_data.items():
                            if key not in ['success', 'webhook_url', 'status_code', 'response']:
                                self.stdout.write(f'  {key}: {value}')
                    
                    # Additional health check
                    self.stdout.write('\n' + '-'*30)
                    self.stdout.write('HEALTH CHECK')
                    self.stdout.write('-'*30)
                    
                    if status_code == 200:
                        self.stdout.write(
                            self.style.SUCCESS('✓ Webhook endpoint is responding correctly')
                        )
                    elif status_code in [201, 202]:
                        self.stdout.write(
                            self.style.SUCCESS('✓ Webhook endpoint accepted the test')
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(f'⚠ Unexpected status code: {status_code}')
                        )
                    
                else:
                    self.stdout.write(
                        self.style.ERROR('✗ Webhook test FAILED!')
                    )
                    
                    error = test_data.get('error', 'Unknown error')
                    self.stdout.write(f'Error: {error}')
                    
                    if verbose and test_data:
                        self.stdout.write('\nError Details:')
                        for key, value in test_data.items():
                            self.stdout.write(f'  {key}: {value}')
            else:
                self.stdout.write(
                    self.style.ERROR('✗ Webhook test request FAILED!')
                )
                message = test_result.get('message', 'Unknown error')
                self.stdout.write(f'Error: {message}')
                
                if verbose:
                    self.stdout.write('\nFull Response:')
                    for key, value in test_result.items():
                        self.stdout.write(f'  {key}: {value}')

            # Recommendations
            self.stdout.write('\n' + '-'*30)
            self.stdout.write('RECOMMENDATIONS')
            self.stdout.write('-'*30)
            
            if test_result.get('status') == 'success' and test_result.get('test_result', {}).get('success'):
                self.stdout.write('✓ Webhook configuration is working correctly')
                self.stdout.write('✓ External payment service can reach your webhook endpoint')
                self.stdout.write('✓ Ready to receive payment notifications')
            else:
                self.stdout.write('⚠ Webhook configuration needs attention:')
                self.stdout.write('  1. Check that your webhook URL is accessible from the internet')
                self.stdout.write('  2. Verify that your webhook endpoint is running')
                self.stdout.write('  3. Check firewall and network settings')
                self.stdout.write('  4. Ensure SSL certificate is valid (if using HTTPS)')

        except PaymentServiceError as e:
            raise CommandError(f'Payment service error: {str(e)}')
        except Exception as e:
            logger.error(f'Webhook test failed: {e}')
            raise CommandError(f'Unexpected error: {str(e)}')
