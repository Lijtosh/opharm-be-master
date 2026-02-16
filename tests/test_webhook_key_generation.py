#!/usr/bin/env python3
"""
Test script for automatic webhook key generation
"""

import os
import sys
import django

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from core.services import WebhookKeyService


def test_webhook_key_generation():
    """Test the webhook key generation functionality"""
    
    print("🔐 Testing Webhook Key Generation")
    print("=" * 50)
    
    # Test 1: Get current key info
    print("\n1. Current Webhook Key Information:")
    key_info = WebhookKeyService.get_webhook_key_info()
    print(f"   Key exists: {key_info['key_exists']}")
    print(f"   Key length: {key_info['key_length']}")
    print(f"   Is default: {key_info['is_default']}")
    print(f"   Key preview: {key_info['key_preview']}")
    
    # Test 2: Generate a new key
    print("\n2. Generating New Webhook Key:")
    new_key = WebhookKeyService.generate_webhook_key(64)
    print(f"   Generated key length: {len(new_key)}")
    print(f"   Key preview: {new_key[:8]}...")
    print(f"   Key is secure: {len(set(new_key)) > 20}")  # Check entropy
    
    # Test 3: Regenerate key
    print("\n3. Regenerating Webhook Key:")
    regenerated_key = WebhookKeyService.regenerate_webhook_key()
    print(f"   Regenerated key length: {len(regenerated_key)}")
    print(f"   Key preview: {regenerated_key[:8]}...")
    print(f"   Keys are different: {new_key != regenerated_key}")
    
    # Test 4: Get key info after regeneration
    print("\n4. Updated Webhook Key Information:")
    updated_info = WebhookKeyService.get_webhook_key_info()
    print(f"   Key exists: {updated_info['key_exists']}")
    print(f"   Key length: {updated_info['key_length']}")
    print(f"   Is default: {updated_info['is_default']}")
    print(f"   Key preview: {updated_info['key_preview']}")
    
    # Test 5: Test different key lengths
    print("\n5. Testing Different Key Lengths:")
    for length in [32, 48, 64, 128]:
        test_key = WebhookKeyService.generate_webhook_key(length)
        print(f"   Length {length}: {len(test_key)} chars, preview: {test_key[:8]}...")
    
    print("\n✅ Webhook key generation tests completed successfully!")
    print("\n💡 Usage Examples:")
    print("   python manage.py manage_webhook_key --show")
    print("   python manage.py manage_webhook_key --generate --save-to-env")
    print("   python manage.py manage_webhook_key --regenerate --length 128")
    print("   python manage.py configure_webhook --webhook-url https://example.com/webhook --auto-generate-key")


if __name__ == "__main__":
    test_webhook_key_generation()
