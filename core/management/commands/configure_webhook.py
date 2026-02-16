from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from core.services import SubscriptionPaymentService, PaymentServiceError, WebhookKeyService
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Configure webhook settings with external payment service'

    def add_arguments(self, parser):
        parser.add_argument(
            '--webhook-url',
            type=str,
            required=True,
            help='Webhook URL where external service should send notifications'
        )
        parser.add_argument(
            '--webhook-secret',
            type=str,
            help='Webhook secret key for signature verification (optional)'
        )
        parser.add_argument(
            '--auto-generate-key',
            action='store_true',
            help='Automatically generate a secure webhook key'
        )
        parser.add_argument(
            '--regenerate-key',
            action='store_true',
            help='Regenerate the webhook key'
        )
        parser.add_argument(
            '--save-key-to-env',
            action='store_true',
            help='Save the webhook key to .env file for persistence'
        )
        parser.add_argument(
            '--key-length',
            type=int,
            default=64,
            help='Length of the webhook key when auto-generating (default: 64)'
        )
        parser.add_argument(
            '--enable',
            action='store_true',
            default=True,
            help='Enable webhooks (default: True)'
        )
        parser.add_argument(
            '--disable',
            action='store_true',
            help='Disable webhooks'
        )
        parser.add_argument(
            '--test',
            action='store_true',
            help='Test webhook configuration after setting it up'
        )
        parser.add_argument(
            '--show-key-info',
            action='store_true',
            help='Show information about the current webhook key'
        )

    def handle(self, *args, **options):
        webhook_url = options['webhook_url']
        webhook_secret = options.get('webhook_secret')
        auto_generate_key = options.get('auto_generate_key', False)
        regenerate_key = options.get('regenerate_key', False)
        save_key_to_env = options.get('save_key_to_env', False)
        key_length = options.get('key_length', 64)
        webhook_enabled = not options.get('disable', False)
        test_webhook = options.get('test', False)
        show_key_info = options.get('show_key_info', False)

        if options.get('disable'):
            webhook_enabled = False

        # Handle webhook key management
        if show_key_info:
            self._show_key_info()
            return

        if regenerate_key:
            webhook_secret = WebhookKeyService.regenerate_webhook_key()
            self.stdout.write(
                self.style.SUCCESS(f'✓ Regenerated webhook key (length: {len(webhook_secret)})')
            )
            if save_key_to_env:
                if WebhookKeyService.save_webhook_key_to_file(webhook_secret):
                    self.stdout.write(
                        self.style.SUCCESS('✓ Webhook key saved to .env file')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING('⚠ Failed to save webhook key to .env file')
                    )

        elif auto_generate_key:
            webhook_secret = WebhookKeyService.generate_webhook_key(key_length)
            self.stdout.write(
                self.style.SUCCESS(f'✓ Generated new webhook key (length: {len(webhook_secret)})')
            )
            if save_key_to_env:
                if WebhookKeyService.save_webhook_key_to_file(webhook_secret):
                    self.stdout.write(
                        self.style.SUCCESS('✓ Webhook key saved to .env file')
                    )
                else:
                    self.stdout.write(
                        self.style.WARNING('⚠ Failed to save webhook key to .env file')
                    )

        elif not webhook_secret:
            # Use existing key or generate if needed
            webhook_secret = WebhookKeyService.get_webhook_key()
            if webhook_secret == 'your-webhook-secret-key':
                webhook_secret = WebhookKeyService.generate_webhook_key(key_length)
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Auto-generated webhook key (length: {len(webhook_secret)})')
                )
                if save_key_to_env:
                    if WebhookKeyService.save_webhook_key_to_file(webhook_secret):
                        self.stdout.write(
                            self.style.SUCCESS('✓ Webhook key saved to .env file')
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING('⚠ Failed to save webhook key to .env file')
                        )

        self.stdout.write(
            self.style.SUCCESS(f'Configuring webhook with external payment service...')
        )

        try:
            # Initialize payment service
            payment_service = SubscriptionPaymentService()

            # Configure webhook
            self.stdout.write(f'Webhook URL: {webhook_url}')
            self.stdout.write(f'Webhook enabled: {webhook_enabled}')
            if webhook_secret:
                self.stdout.write('Webhook secret: [CONFIGURED]')
                self.stdout.write(f'  Key length: {len(webhook_secret)}')
                self.stdout.write(f'  Key preview: {webhook_secret[:8]}...')
            else:
                self.stdout.write('Webhook secret: [NOT SET]')

            result = payment_service.configure_webhook(
                webhook_url=webhook_url,
                webhook_secret=webhook_secret,
                webhook_enabled=webhook_enabled
            )

            if result.get('status') == 'success':
                self.stdout.write(
                    self.style.SUCCESS('✓ Webhook configuration updated successfully!')
                )
                
                # Display settings
                settings_data = result.get('settings', {})
                self.stdout.write('\nWebhook Settings:')
                for key, value in settings_data.items():
                    if key == 'webhook_secret':
                        value = '[HIDDEN]' if value else '[NOT SET]'
                    self.stdout.write(f'  {key}: {value}')

                # Test webhook if requested
                if test_webhook:
                    self.stdout.write('\nTesting webhook configuration...')
                    test_result = payment_service.test_webhook()
                    
                    if test_result.get('status') == 'success':
                        test_data = test_result.get('test_result', {})
                        if test_data.get('success'):
                            self.stdout.write(
                                self.style.SUCCESS('✓ Webhook test successful!')
                            )
                            self.stdout.write(f'  Status Code: {test_data.get("status_code")}')
                            self.stdout.write(f'  Response: {test_data.get("response")}')
                        else:
                            self.stdout.write(
                                self.style.ERROR('✗ Webhook test failed!')
                            )
                            self.stdout.write(f'  Error: {test_data.get("error", "Unknown error")}')
                    else:
                        self.stdout.write(
                            self.style.ERROR(f'✗ Webhook test failed: {test_result.get("message", "Unknown error")}')
                        )
            else:
                raise CommandError(f'Failed to configure webhook: {result.get("message", "Unknown error")}')

        except PaymentServiceError as e:
            raise CommandError(f'Payment service error: {str(e)}')
        except Exception as e:
            logger.error(f'Webhook configuration failed: {e}')
            raise CommandError(f'Unexpected error: {str(e)}')

    def _show_key_info(self):
        """Display information about the current webhook key"""
        key_info = WebhookKeyService.get_webhook_key_info()
        
        self.stdout.write('\nWebhook Key Information:')
        self.stdout.write(f'  Key exists: {key_info["key_exists"]}')
        self.stdout.write(f'  Key length: {key_info["key_length"]}')
        self.stdout.write(f'  Is default: {key_info["is_default"]}')
        self.stdout.write(f'  Key preview: {key_info["key_preview"]}')
        
        if not key_info["key_exists"] or key_info["is_default"]:
            self.stdout.write(
                self.style.WARNING('\n⚠ Warning: Using default or missing webhook key!')
            )
            self.stdout.write('  Consider using --auto-generate-key to generate a secure key.')
        else:
            self.stdout.write(
                self.style.SUCCESS('\n✓ Webhook key is properly configured')
            )
