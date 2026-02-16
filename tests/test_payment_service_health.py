#!/usr/bin/env python3
"""
Payment Service Health Check Script
This script tests the health of the payment service and all its components
"""

import os
import sys
import json
import logging
import requests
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
from core.microservice_client import create_payment_client, create_payment_service, PaymentGatewayError


def test_environment_variables():
    """Test if required environment variables are set"""
    print("\n🔧 Testing Environment Variables...")
    
    required_vars = {
        'OPAY_API_KEY': 'Payment Gateway API Key',
        'OPAY_WEBHOOK_SECRET': 'Webhook Secret (optional but recommended)',
    }
    
    optional_vars = {
        'OPAY_BASE_URL': 'Payment Gateway Base URL',
    }
    
    all_good = True
    
    # Check required variables
    for var, description in required_vars.items():
        value = os.getenv(var)
        if value:
            if var == 'OPAY_API_KEY':
                print(f"✅ {description}: {'*' * 20}{value[-4:]}")
            elif var == 'OPAY_WEBHOOK_SECRET':
                print(f"✅ {description}: {'*' * 20}{value[-4:]}")
            else:
                print(f"✅ {description}: {value}")
        else:
            if var == 'OPAY_WEBHOOK_SECRET':
                print(f"⚠️ {description}: Not set (webhook verification will be disabled)")
            else:
                print(f"❌ {description}: Not set")
                all_good = False
    
    # Check optional variables
    for var, description in optional_vars.items():
        value = os.getenv(var)
        if value:
            print(f"✅ {description}: {value}")
        else:
            print(f"ℹ️ {description}: Not set (using default)")
    
    return all_good


def test_payment_gateway_connectivity():
    """Test connectivity to payment gateway"""
    print("\n🔗 Testing Payment Gateway Connectivity...")
    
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
        print(f"❌ Connectivity test failed: {e}")
        return False


def test_payment_gateway_api():
    """Test payment gateway API endpoints"""
    print("\n🌐 Testing Payment Gateway API...")
    
    try:
        client = create_payment_client()
        
        # Test transaction history endpoint
        print("   Testing transaction history endpoint...")
        try:
            history = client.get_transaction_history(page=1, page_size=1)
            print("   ✅ Transaction history endpoint accessible")
        except Exception as e:
            print(f"   ⚠️ Transaction history endpoint: {str(e)[:100]}...")
        
        # Test transaction status endpoint
        print("   Testing transaction status endpoint...")
        try:
            # Use a test transaction ID
            status = client.get_transaction_status(1)
            print("   ✅ Transaction status endpoint accessible")
        except Exception as e:
            print(f"   ⚠️ Transaction status endpoint: {str(e)[:100]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ API test failed: {e}")
        return False


def test_webhook_endpoint():
    """Test webhook endpoint accessibility"""
    print("\n🔔 Testing Webhook Endpoint...")
    
    try:
        # Test local webhook endpoint
        base_url = "http://localhost:8001"
        webhook_url = f"{base_url}/api/v1/webhooks/health/"
        
        print(f"   Testing webhook health endpoint: {webhook_url}")
        
        try:
            response = requests.get(webhook_url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                print(f"   ✅ Webhook health check: {data.get('status', 'unknown')}")
                print(f"   ✅ Gateway connectivity: {data.get('gateway_connectivity', 'unknown')}")
                return True
            else:
                print(f"   ❌ Webhook health check failed: HTTP {response.status_code}")
                return False
        except requests.exceptions.ConnectionError:
            print("   ⚠️ Webhook endpoint not accessible (Django server may not be running)")
            print("   💡 Start Django server: python manage.py runserver 8001")
            return False
        except Exception as e:
            print(f"   ❌ Webhook test failed: {e}")
            return False
            
    except Exception as e:
        print(f"❌ Webhook endpoint test failed: {e}")
        return False


def test_payment_service_components():
    """Test payment service components"""
    print("\n⚙️ Testing Payment Service Components...")
    
    try:
        from core.microservice_client import create_payment_service
        
        # Test payment service creation
        payment_service = create_payment_service()
        print("✅ Payment service created successfully")
        
        # Test client creation
        client = create_payment_client()
        print("✅ Payment client created successfully")
        
        # Test webhook signature verification
        test_payload = '{"test": "data"}'
        test_secret = "test_secret"
        
        import hmac
        import hashlib
        
        expected_signature = hmac.new(
            test_secret.encode('utf-8'),
            test_payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        is_valid = client.verify_webhook_signature(
            payload=test_payload,
            signature=expected_signature,
            timestamp="2024-01-15T10:00:00Z"
        )
        
        if is_valid:
            print("✅ Webhook signature verification works")
        else:
            print("❌ Webhook signature verification failed")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Component test failed: {e}")
        return False


def test_django_integration():
    """Test Django integration"""
    print("\n🐍 Testing Django Integration...")
    
    try:
        # Test Django settings
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
        import django
        django.setup()
        
        print("✅ Django setup successful")
        
        # Test model imports
        try:
            from core.models import TenantSubscription, SubscriptionPayment
            print("✅ Core models accessible")
        except Exception as e:
            print(f"❌ Core models import failed: {e}")
            return False
        
        # Test service imports
        try:
            from core.services import SubscriptionPaymentService, CheckoutSessionService
            print("✅ Core services accessible")
        except Exception as e:
            print(f"❌ Core services import failed: {e}")
            return False
        
        # Test webhook handler imports
        try:
            from core.webhook_handler import webhook_handler
            print("✅ Webhook handler accessible")
        except Exception as e:
            print(f"❌ Webhook handler import failed: {e}")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Django integration test failed: {e}")
        return False


def test_payment_methods():
    """Test payment method validation"""
    print("\n💳 Testing Payment Methods...")
    
    try:
        payment_service = create_payment_service()
        
        # Test data
        test_data = {
            'order_id': 'health_test_001',
            'amount': 100.0,
            'customer_phone': '254700000000',
            'customer_email': 'test@example.com',
            'customer_id': 'health_test_cust',
            'description': 'Health check payment'
        }
        
        methods = ['wallet', 'mpesa', 'card']
        
        for method in methods:
            try:
                print(f"   Testing {method} payment method...")
                
                if method == 'wallet':
                    result = payment_service.process_wallet_payment(**test_data)
                elif method == 'mpesa':
                    result = payment_service.process_mpesa_payment(
                        order_id=test_data['order_id'],
                        amount=test_data['amount'],
                        customer_phone=test_data['customer_phone'],
                        customer_id=test_data['customer_id'],
                        description=test_data['description']
                    )
                elif method == 'card':
                    result = payment_service.process_card_payment(
                        order_id=test_data['order_id'],
                        amount=test_data['amount'],
                        customer_email=test_data['customer_email'],
                        customer_id=test_data['customer_id'],
                        description=test_data['description']
                    )
                
                # Test response handling
                processed_result = payment_service.handle_payment_response(result)
                print(f"   ✅ {method}: {processed_result['status']}")
                
            except PaymentGatewayError as e:
                print(f"   ⚠️ {method}: Gateway error (expected in test environment)")
            except Exception as e:
                print(f"   ❌ {method}: {str(e)[:50]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ Payment methods test failed: {e}")
        return False


def test_error_handling():
    """Test error handling"""
    print("\n⚠️ Testing Error Handling...")
    
    try:
        payment_service = create_payment_service()
        
        # Test with invalid data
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
            print(f"✅ Validation error caught: {e}")
        except PaymentGatewayError as e:
            print(f"✅ Payment gateway error caught: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error handling test failed: {e}")
        return False


def test_webhook_signature_verification():
    """Test webhook signature verification"""
    print("\n🔐 Testing Webhook Signature Verification...")
    
    try:
        client = create_payment_client()
        
        # Test payload and signature
        test_payload = '{"test": "data"}'
        test_secret = "test_secret"
        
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


def generate_health_report():
    """Generate a comprehensive health report"""
    print("\n📊 Generating Health Report...")
    
    report = {
        'timestamp': datetime.now().isoformat(),
        'environment': {
            'api_key_configured': bool(os.getenv('OPAY_API_KEY')),
            'webhook_secret_configured': bool(os.getenv('OPAY_WEBHOOK_SECRET')),
            'base_url_configured': bool(os.getenv('OPAY_BASE_URL')),
        },
        'connectivity': {
            'gateway_accessible': False,
            'webhook_endpoint_accessible': False,
        },
        'components': {
            'django_integration': False,
            'payment_service': False,
            'webhook_handler': False,
        },
        'functionality': {
            'payment_methods': False,
            'error_handling': False,
            'signature_verification': False,
        }
    }
    
    return report


def main():
    """Run comprehensive health check"""
    print("🏥 Payment Service Health Check")
    print("=" * 50)
    
    # Initialize health report
    health_report = generate_health_report()
    
    # Run all health checks
    tests = [
        ("Environment Variables", test_environment_variables),
        ("Payment Gateway Connectivity", test_payment_gateway_connectivity),
        ("Payment Gateway API", test_payment_gateway_api),
        ("Webhook Endpoint", test_webhook_endpoint),
        ("Payment Service Components", test_payment_service_components),
        ("Django Integration", test_django_integration),
        ("Payment Methods", test_payment_methods),
        ("Error Handling", test_error_handling),
        ("Webhook Signature Verification", test_webhook_signature_verification),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
            
            # Update health report
            if test_name == "Environment Variables":
                health_report['environment']['api_key_configured'] = result
            elif test_name == "Payment Gateway Connectivity":
                health_report['connectivity']['gateway_accessible'] = result
            elif test_name == "Webhook Endpoint":
                health_report['connectivity']['webhook_endpoint_accessible'] = result
            elif test_name == "Django Integration":
                health_report['components']['django_integration'] = result
            elif test_name == "Payment Service Components":
                health_report['components']['payment_service'] = result
            elif test_name == "Payment Methods":
                health_report['functionality']['payment_methods'] = result
            elif test_name == "Error Handling":
                health_report['functionality']['error_handling'] = result
            elif test_name == "Webhook Signature Verification":
                health_report['functionality']['signature_verification'] = result
                
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Health Check Results:")
    print("=" * 50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    # Health status
    if passed == total:
        print("🎉 Payment service is HEALTHY!")
        print("✅ All components are working correctly")
    elif passed >= total * 0.8:
        print("⚠️ Payment service is MOSTLY HEALTHY")
        print("⚠️ Some components need attention")
    else:
        print("❌ Payment service is UNHEALTHY")
        print("❌ Multiple components need attention")
    
    # Recommendations
    print("\n📝 Recommendations:")
    
    if not health_report['environment']['api_key_configured']:
        print("🔑 Set OPAY_API_KEY environment variable")
    
    if not health_report['environment']['webhook_secret_configured']:
        print("🔐 Set OPAY_WEBHOOK_SECRET for production security")
    
    if not health_report['connectivity']['gateway_accessible']:
        print("🌐 Check payment gateway connectivity and API key")
    
    if not health_report['connectivity']['webhook_endpoint_accessible']:
        print("🔔 Start Django server: python manage.py runserver 8001")
    
    if not health_report['components']['django_integration']:
        print("🐍 Check Django setup and database connection")
    
    # Save health report
    with open('payment_service_health_report.json', 'w') as f:
        json.dump(health_report, f, indent=2)
    
    print(f"\n📄 Health report saved to: payment_service_health_report.json")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
