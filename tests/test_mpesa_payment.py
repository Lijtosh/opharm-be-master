#!/usr/bin/env python3
"""
Test M-Pesa payment to specific phone number
"""

import os
import sys
import json
import logging
from datetime import datetime

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
import django
django.setup()

from core.microservice_client import create_payment_service, PaymentGatewayError


def test_mpesa_payment():
    """Test M-Pesa payment to specific phone number"""
    print("📱 Testing M-Pesa Payment")
    print("=" * 50)
    
    try:
        # Create payment service
        payment_service = create_payment_service()
        print("✅ Payment service created")
        
        # Test data
        phone_number = "0769466120"
        amount = 1.0
        order_id = f"test_mpesa_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        print(f"📞 Phone Number: {phone_number}")
        print(f"💰 Amount: KES {amount}")
        print(f"🆔 Order ID: {order_id}")
        print()
        
        # Format phone number (ensure it's in international format)
        if phone_number.startswith('0'):
            formatted_phone = '254' + phone_number[1:]
        elif phone_number.startswith('254'):
            formatted_phone = phone_number
        else:
            formatted_phone = '254' + phone_number
        
        print(f"📱 Formatted Phone: {formatted_phone}")
        print()
        
        # Process M-Pesa payment
        print("🔄 Processing M-Pesa payment...")
        try:
            result = payment_service.process_mpesa_payment(
                order_id=order_id,
                amount=amount,
                customer_phone=formatted_phone,
                customer_id=f"test_customer_{datetime.now().strftime('%H%M%S')}",
                description=f"Test M-Pesa payment to {phone_number}"
            )
            
            print("✅ Payment request sent successfully!")
            print("📊 Raw Response:")
            print(json.dumps(result, indent=2))
            print()
            
            # Handle the response
            processed_result = payment_service.handle_payment_response(result)
            print("🔍 Processed Response:")
            print(json.dumps(processed_result, indent=2))
            print()
            
            # Check payment status
            status = processed_result.get('status', 'unknown')
            transaction_id = processed_result.get('transaction_id', 'unknown')
            message = processed_result.get('message', 'No message')
            
            print("📈 Payment Status Summary:")
            print(f"   Status: {status}")
            print(f"   Transaction ID: {transaction_id}")
            print(f"   Message: {message}")
            
            if status == 'completed':
                print("🎉 Payment completed successfully!")
                print("💡 The payment was processed immediately")
            elif status == 'processing':
                print("⏳ Payment is processing")
                print("💡 You should receive an M-Pesa prompt on your phone")
                print("💡 Complete the payment and check webhook notifications")
            elif status == 'failed':
                print("❌ Payment failed")
                print(f"💡 Reason: {message}")
            else:
                print(f"⚠️ Unknown status: {status}")
            
            return True
            
        except PaymentGatewayError as e:
            print(f"❌ Payment gateway error: {e}")
            print("💡 This might be due to:")
            print("   - Invalid phone number format")
            print("   - Insufficient test environment setup")
            print("   - Gateway configuration issues")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_phone_number_formats():
    """Test different phone number formats"""
    print("\n📱 Testing Phone Number Formats")
    print("=" * 50)
    
    test_numbers = [
        "0769466120",
        "769466120", 
        "254769466120",
        "+254769466120"
    ]
    
    for phone in test_numbers:
        # Format phone number
        if phone.startswith('+254'):
            formatted = phone[1:]
        elif phone.startswith('0'):
            formatted = '254' + phone[1:]
        elif phone.startswith('254'):
            formatted = phone
        else:
            formatted = '254' + phone
            
        print(f"   {phone:15} → {formatted}")


if __name__ == "__main__":
    print("🏥 M-Pesa Payment Test")
    print("=" * 50)
    
    # Test phone number formatting
    test_phone_number_formats()
    
    # Test the actual payment
    success = test_mpesa_payment()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ M-Pesa payment test completed successfully!")
    else:
        print("❌ M-Pesa payment test failed!")
    
    print("\n💡 Next Steps:")
    print("   1. Check your phone for M-Pesa prompt")
    print("   2. Complete the payment if prompted")
    print("   3. Monitor webhook notifications")
    print("   4. Check transaction status via API")
