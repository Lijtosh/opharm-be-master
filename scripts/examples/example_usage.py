#!/usr/bin/env python3
"""
Example usage of the Ohospital Payment Gateway Microservice Client
This script demonstrates how to integrate payment processing into your application
"""

import os
import sys
import json
from datetime import datetime

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import the microservice client
from core.microservice_client import create_payment_service, PaymentGatewayError


def example_wallet_payment():
    """Example: Process a wallet payment"""
    print("💰 Processing Wallet Payment...")
    
    payment_service = create_payment_service()
    
    try:
        # Process wallet payment
        result = payment_service.process_wallet_payment(
            order_id="order_wallet_001",
            amount=1500.0,
            customer_phone="254700000000",
            customer_email="customer@example.com",
            customer_id="cust_001",
            description="Payment for consultation services"
        )
        
        # Handle the response
        processed_result = payment_service.handle_payment_response(result)
        
        print(f"✅ Payment Result: {processed_result['status']}")
        print(f"   Message: {processed_result['message']}")
        print(f"   Action Required: {processed_result['action_required']}")
        
        if processed_result['status'] == 'completed':
            print("   🎉 Payment completed successfully!")
            # Update your order status here
            update_order_status(processed_result['external_reference'], 'paid')
            
        elif processed_result['status'] == 'processing':
            print("   ⏳ Payment is being processed...")
            # Wait for webhook notification
            
        else:
            print(f"   ❌ Payment failed: {processed_result['message']}")
            # Handle payment failure
            
    except PaymentGatewayError as e:
        print(f"❌ Payment gateway error: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")


def example_mpesa_payment():
    """Example: Process an M-Pesa payment"""
    print("\n📱 Processing M-Pesa Payment...")
    
    payment_service = create_payment_service()
    
    try:
        # Process M-Pesa payment
        result = payment_service.process_mpesa_payment(
            order_id="order_mpesa_001",
            amount=2500.0,
            customer_phone="254700000001",
            customer_id="cust_002",
            description="M-Pesa payment for medication"
        )
        
        # Handle the response
        processed_result = payment_service.handle_payment_response(result)
        
        print(f"✅ Payment Result: {processed_result['status']}")
        print(f"   Message: {processed_result['message']}")
        print(f"   Action Required: {processed_result['action_required']}")
        
        if processed_result['action_required'] == 'wait_for_webhook':
            print("   📞 M-Pesa payment initiated. Customer will receive SMS prompt.")
            print("   ⏳ Waiting for webhook notification...")
            # The webhook will be received at /api/v1/webhooks/payments/
            # and will automatically update the order status
            
    except PaymentGatewayError as e:
        print(f"❌ Payment gateway error: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")


def example_card_payment():
    """Example: Process a card payment"""
    print("\n💳 Processing Card Payment...")
    
    payment_service = create_payment_service()
    
    try:
        # Process card payment
        result = payment_service.process_card_payment(
            order_id="order_card_001",
            amount=3000.0,
            customer_email="customer@example.com",
            customer_id="cust_003",
            description="Card payment for laboratory tests"
        )
        
        # Handle the response
        processed_result = payment_service.handle_payment_response(result)
        
        print(f"✅ Payment Result: {processed_result['status']}")
        print(f"   Message: {processed_result['message']}")
        print(f"   Action Required: {processed_result['action_required']}")
        
        if processed_result['status'] == 'completed':
            print("   🎉 Card payment completed!")
            update_order_status(processed_result['external_reference'], 'paid')
            
    except PaymentGatewayError as e:
        print(f"❌ Payment gateway error: {e}")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")


def example_error_handling():
    """Example: Handle payment errors"""
    print("\n⚠️ Testing Error Handling...")
    
    payment_service = create_payment_service()
    
    try:
        # Try to process payment with invalid data
        result = payment_service.process_wallet_payment(
            order_id="",  # Invalid empty order ID
            amount=-100,  # Invalid negative amount
            customer_phone="invalid_phone",
            customer_email="invalid_email",
            customer_id="",
            description="Test error handling"
        )
        
    except ValueError as e:
        print(f"✅ Validation error caught: {e}")
    except PaymentGatewayError as e:
        print(f"✅ Payment gateway error caught: {e}")
        
        # Handle specific error types
        if "user_not_found" in str(e):
            print("   💡 Customer not found. Guide them to register first.")
        elif "insufficient_balance" in str(e):
            print("   💡 Insufficient wallet balance. Suggest M-Pesa payment.")
        elif "authentication_failed" in str(e):
            print("   💡 API key issue. Check configuration.")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")


def update_order_status(order_id, status):
    """Example function to update order status in your system"""
    print(f"   📝 Updating order {order_id} status to {status}")
    # TODO: Implement your order status update logic here
    # This could involve:
    # - Updating database records
    # - Sending notifications
    # - Updating inventory
    # - Generating receipts


def example_webhook_processing():
    """Example: How webhooks are processed automatically"""
    print("\n🔔 Webhook Processing (Automatic)")
    print("   When a payment is completed or failed, the payment gateway")
    print("   sends a webhook to: /api/v1/webhooks/payments/")
    print("   ")
    print("   The webhook handler automatically:")
    print("   ✅ Verifies the webhook signature")
    print("   ✅ Parses the webhook data")
    print("   ✅ Updates order status")
    print("   ✅ Sends notifications")
    print("   ✅ Returns success response")
    print("   ")
    print("   Example webhook payload:")
    print("   {")
    print('     "event_type": "payment.completed",')
    print('     "external_reference": "order_123456",')
    print('     "amount": 5000.0,')
    print('     "payment_method": "mpesa"')
    print("   }")


def main():
    """Run all examples"""
    print("🚀 Ohospital Payment Gateway Microservice Examples")
    print("=" * 50)
    
    # Check environment setup
    api_key = os.getenv('OPAY_API_KEY')
    if not api_key:
        print("❌ OPAY_API_KEY not set. Please set your API key first:")
        print("   export OPAY_API_KEY='your_api_key_here'")
        return
    
    print("✅ API Key configured")
    
    # Run examples
    example_wallet_payment()
    example_mpesa_payment()
    example_card_payment()
    example_error_handling()
    example_webhook_processing()
    
    print("\n" + "=" * 50)
    print("📝 Integration Notes:")
    print("1. Set up environment variables (OPAY_API_KEY, OPAY_WEBHOOK_SECRET)")
    print("2. Configure your webhook endpoint at /api/v1/webhooks/payments/")
    print("3. Implement your order status update logic")
    print("4. Add notification services (SMS, email)")
    print("5. Test thoroughly before going live")
    print("6. Monitor payment processing and webhook delivery")


if __name__ == "__main__":
    main()
