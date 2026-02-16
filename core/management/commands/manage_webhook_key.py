from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from core.services import WebhookKeyService
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Manage webhook secret keys'

    def add_arguments(self, parser):
        parser.add_argument(
            '--generate',
            action='store_true',
            help='Generate a new webhook key'
        )
        parser.add_argument(
            '--regenerate',
            action='store_true',
            help='Regenerate the webhook key'
        )
        parser.add_argument(
            '--show',
            action='store_true',
            help='Show current webhook key information'
        )
        parser.add_argument(
            '--save-to-env',
            action='store_true',
            help='Save the current key to .env file'
        )
        parser.add_argument(
            '--length',
            type=int,
            default=64,
            help='Length of the webhook key (default: 64)'
        )
        parser.add_argument(
            '--env-file',
            type=str,
            help='Path to .env file (default: project root .env)'
        )

    def handle(self, *args, **options):
        generate = options.get('generate', False)
        regenerate = options.get('regenerate', False)
        show = options.get('show', False)
        save_to_env = options.get('save_to_env', False)
        length = options.get('length', 64)
        env_file = options.get('env_file')

        # If no specific action is requested, show key info by default
        if not any([generate, regenerate, show, save_to_env]):
            show = True

        try:
            if show:
                self._show_key_info()

            if generate:
                self._generate_key(length, save_to_env, env_file)

            if regenerate:
                self._regenerate_key(length, save_to_env, env_file)

            if save_to_env and not (generate or regenerate):
                self._save_current_key_to_env(env_file)

        except Exception as e:
            logger.error(f'Webhook key management failed: {e}')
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
            self.stdout.write('  Consider using --generate to create a secure key.')
        else:
            self.stdout.write(
                self.style.SUCCESS('\n✓ Webhook key is properly configured')
            )

    def _generate_key(self, length, save_to_env, env_file):
        """Generate a new webhook key"""
        new_key = WebhookKeyService.generate_webhook_key(length)
        
        self.stdout.write(
            self.style.SUCCESS(f'\n✓ Generated new webhook key (length: {len(new_key)})')
        )
        self.stdout.write(f'  Key preview: {new_key[:8]}...')
        
        if save_to_env:
            self._save_key_to_env(new_key, env_file)

    def _regenerate_key(self, length, save_to_env, env_file):
        """Regenerate the webhook key"""
        new_key = WebhookKeyService.regenerate_webhook_key()
        
        self.stdout.write(
            self.style.SUCCESS(f'\n✓ Regenerated webhook key (length: {len(new_key)})')
        )
        self.stdout.write(f'  Key preview: {new_key[:8]}...')
        
        if save_to_env:
            self._save_key_to_env(new_key, env_file)

    def _save_current_key_to_env(self, env_file):
        """Save the current key to .env file"""
        current_key = WebhookKeyService.get_webhook_key()
        self._save_key_to_env(current_key, env_file)

    def _save_key_to_env(self, key, env_file):
        """Save key to .env file"""
        if WebhookKeyService.save_webhook_key_to_file(key, env_file):
            self.stdout.write(
                self.style.SUCCESS('✓ Webhook key saved to .env file')
            )
        else:
            self.stdout.write(
                self.style.WARNING('⚠ Failed to save webhook key to .env file')
            )
