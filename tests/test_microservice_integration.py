#!/usr/bin/env python3
"""
Test script for microservice integration with Ohospital Payment Gateway
This script demonstrates how to use the microservice client to process payments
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

# Import the microservice client
from core.microservice_client import (
    MicroservicePaymentClient, 
    PaymentService, 
    PaymentGatewayError,
    create_payment_client,
    create_payment_service
)


def test_payment_gateway_connection():
    """Test connection to payment gateway"""
    print("\n🔗 Testing Payment Gateway Connection...")
    
    try:
        client = create_payment_client()
        
        # Test health check
        is_healthy = client.health_check()
        
        if is_healthy:
            print("✅ Payment gateway is accessible")
            return True
        else:
            print("❌ Payment gateway is not accessible")
            return False
            
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
        return False


def test_wallet_payment():
    """Test wallet payment processing"""
    print("\n💰 Testing Wallet Payment...")
    
    try:
        payment_service = create_payment_service()
        
        # Test wallet payment
        result = payment_service.process_wallet_payment(
            order_id="test_wallet_001",
            amount=1000.0,
            customer_phone="254700000000",
            customer_email="test@example.com",
            customer_id="test_cust_001",
            description="Test wallet payment"
        )
        
        print(f"✅ Wallet payment initiated")
        print(f"   Transaction ID: {result.get('data', {}).get('transaction_id')}")
        print(f"   Status: {result.get('data', {}).get('payment_status')}")
        print(f"   Reference: {result.get('data', {}).get('external_reference')}")
        
        # Handle the response
        processed_result = payment_service.handle_payment_response(result)
        print(f"   Processed Status: {processed_result['status']}")
        print(f"   Action Required: {processed_result['action_required']}")
        
        return True
        
    except PaymentGatewayError as e:
        print(f"❌ Wallet payment failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def test_mpesa_payment():
    """Test M-Pesa payment processing"""
    print("\n📱 Testing M-Pesa Payment...")
    
    try:
        payment_service = create_payment_service()
        
        # Test M-Pesa payment
        result = payment_service.process_mpesa_payment(
            order_id="test_mpesa_001",
            amount=2000.0,
            customer_phone="254700000001",
            customer_id="test_cust_002",
            description="Test M-Pesa payment"
        )
        
        print(f"✅ M-Pesa payment initiated")
        print(f"   Transaction ID: {result.get('data', {}).get('transaction_id')}")
        print(f"   Status: {result.get('data', {}).get('payment_status')}")
        print(f"   Reference: {result.get('data', {}).get('external_reference')}")
        
        # Handle the response
        processed_result = payment_service.handle_payment_response(result)
        print(f"   Processed Status: {processed_result['status']}")
        print(f"   Action Required: {processed_result['action_required']}")
        
        return True
        
    except PaymentGatewayError as e:
        print(f"❌ M-Pesa payment failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def test_card_payment():
    """Test card payment processing"""
    print("\n💳 Testing Card Payment...")
    
    try:
        payment_service = create_payment_service()
        
        # Test card payment
        result = payment_service.process_card_payment(
            order_id="test_card_001",
            amount=1500.0,
            customer_email="test@example.com",
            customer_id="test_cust_003",
            description="Test card payment"
        )
        
        print(f"✅ Card payment initiated")
        print(f"   Transaction ID: {result.get('data', {}).get('transaction_id')}")
        print(f"   Status: {result.get('data', {}).get('payment_status')}")
        print(f"   Reference: {result.get('data', {}).get('external_reference')}")
        
        # Handle the response
        processed_result = payment_service.handle_payment_response(result)
        print(f"   Processed Status: {processed_result['status']}")
        print(f"   Action Required: {processed_result['action_required']}")
        
        return True
        
    except PaymentGatewayError as e:
        print(f"❌ Card payment failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def test_transaction_status_check():
    """Test transaction status checking"""
    print("\n📊 Testing Transaction Status Check...")
    
    try:
        client = create_payment_client()
        
        # Test with a sample transaction ID (you would use a real one from a previous payment)
        transaction_id = 1  # This should be a real transaction ID
        
        status = client.get_transaction_status(transaction_id)
        
        print(f"✅ Transaction status retrieved")
        print(f"   Transaction ID: {status.get('transaction_id')}")
        print(f"   Status: {status.get('status')}")
        print(f"   Amount: {status.get('amount')}")
        print(f"   Payment Method: {status.get('payment_method')}")
        
        return True
        
    except PaymentGatewayError as e:
        print(f"❌ Status check failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def test_transaction_history():
    """Test transaction history retrieval"""
    print("\n📋 Testing Transaction History...")
    
    try:
        client = create_payment_client()
        
        # Get transaction history
        history = client.get_transaction_history(page=1, page_size=5)
        
        print(f"✅ Transaction history retrieved")
        print(f"   Total Count: {history.get('pagination', {}).get('total_count', 0)}")
        print(f"   Page: {history.get('pagination', {}).get('page', 1)}")
        print(f"   Page Size: {history.get('pagination', {}).get('page_size', 10)}")
        
        transactions = history.get('transactions', [])
        print(f"   Transactions in this page: {len(transactions)}")
        
        for i, transaction in enumerate(transactions[:3], 1):  # Show first 3
            print(f"     {i}. ID: {transaction.get('transaction_id')} - "
                  f"Amount: {transaction.get('amount')} - "
                  f"Status: {transaction.get('status')}")
        
        return True
        
    except PaymentGatewayError as e:
        print(f"❌ History retrieval failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def test_webhook_signature_verification():
    """Test webhook signature verification"""
    print("\n🔐 Testing Webhook Signature Verification...")
    
    try:
        client = create_payment_client()
        
        # Test payload and signature
        test_payload = '{"test": "data"}'
        test_secret = "test_secret"
        
        # Create signature
        import hmac
        import hashlib
        
        expected_signature = hmac.new(
            test_secret.encode('utf-8'),
            test_payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        # Test verification
        is_valid = client.verify_webhook_signature(
            payload=test_payload,
            signature=expected_signature,
            timestamp="2024-01-15T10:00:00Z"
        )
        
        if is_valid:
            print("✅ Webhook signature verification works correctly")
            return True
        else:
            print("❌ Webhook signature verification failed")
            return False
            
    except Exception as e:
        print(f"❌ Signature verification test failed: {e}")
        return False


def test_error_handling():
    """Test error handling scenarios"""
    print("\n⚠️ Testing Error Handling...")
    
    try:
        payment_service = create_payment_service()
        
        # Test with invalid payment data
        try:
            result = payment_service.process_wallet_payment(
                order_id="",  # Invalid empty order ID
                amount=-100,  # Invalid negative amount
                customer_phone="invalid_phone",
                customer_email="invalid_email",
                customer_id="",
                description="Test error handling"
            )
            print("❌ Should have raised an error for invalid data")
            return False
            
        except ValueError as e:
            print(f"✅ Correctly caught validation error: {e}")
            return True
        except PaymentGatewayError as e:
            print(f"✅ Correctly caught payment gateway error: {e}")
            return True
            
    except Exception as e:
        print(f"❌ Error handling test failed: {e}")
        return False


def main():
    """Run all integration tests"""
    print("🚀 Ohospital Payment Gateway Microservice Integration Tests")
    print("=" * 60)
    
    # Check environment variables
    print("\n🔧 Environment Check:")
    api_key = os.getenv('OPAY_API_KEY')
    webhook_secret = os.getenv('OPAY_WEBHOOK_SECRET')
    base_url = os.getenv('OPAY_BASE_URL', 'https://pay.ohospital.health')
    
    if api_key:
        print(f"✅ API Key: {'*' * 20}{api_key[-4:]}")
    else:
        print("❌ OPAY_API_KEY not set")
        return
    
    if webhook_secret:
        print(f"✅ Webhook Secret: {'*' * 20}{webhook_secret[-4:]}")
    else:
        print("⚠️ OPAY_WEBHOOK_SECRET not set (webhook verification will be disabled)")
    
    print(f"✅ Base URL: {base_url}")
    
    # Run tests
    tests = [
        ("Connection Test", test_payment_gateway_connection),
        ("Wallet Payment", test_wallet_payment),
        ("M-Pesa Payment", test_mpesa_payment),
        ("Card Payment", test_card_payment),
        ("Transaction Status", test_transaction_status_check),
        ("Transaction History", test_transaction_history),
        ("Webhook Signature", test_webhook_signature_verification),
        ("Error Handling", test_error_handling),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Results Summary:")
    print("=" * 60)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Microservice integration is working correctly.")
    else:
        print("⚠️ Some tests failed. Please check the configuration and try again.")
    
    print("\n📝 Next Steps:")
    print("1. Set up your webhook endpoint at /api/v1/webhooks/payments/")
    print("2. Configure your payment gateway credentials")
    print("3. Test with real payment data")
    print("4. Implement your order status update logic")
    print("5. Add notification services (SMS, email)")


if __name__ == "__main__":
    main()
