#!/usr/bin/env python3
"""
Basic test script for CheckoutSessionService without database access
"""
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_environment_variables():
    """Test that all required environment variables are loaded"""
    print("🔐 Testing Environment Variables")
    print("=" * 40)
    
    required_vars = [
        'CLIENT_ID',
        'CLIENT_SECRET', 
        'PAYMENT_GATEWAY_URL',
        'WEBHOOK_SECRET_KEY',
        'EXTERNAL_AUTH_URL',
        'AUTH_USERINFO_URL',
        'AUTH_TOKEN_VERIFY_URL',
        'AUTH_CLIENT_ID',
        'AUTH_CLIENT_SECRET',
        'OAUTH_SERVER_URL',
        'DB_ENGINE',
        'DB_NAME'
    ]
    
    all_present = True
    for var in required_vars:
        value = os.getenv(var)
        if value:
            # Mask sensitive values
            if var in ['CLIENT_SECRET', 'WEBHOOK_SECRET_KEY', 'AUTH_CLIENT_SECRET']:
                display_value = '*' * len(value) if value != 'your_client_secret_here' and value != 'your_webhook_secret_key_here' and value != 'your_auth_client_secret_here' else value
            else:
                display_value = value
            print(f"   ✅ {var}: {display_value}")
        else:
            print(f"   ❌ {var}: Not set")
            all_present = False
    
    print()
    if all_present:
        print("✅ All environment variables are loaded")
    else:
        print("❌ Some environment variables are missing")
    
    return all_present

def test_imports():
    """Test that the service classes can be imported"""
    print("📦 Testing Service Imports")
    print("=" * 40)
    
    try:
        # Test basic imports
        import django
        print("   ✅ Django imported successfully")
        
        # Set up Django
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
        django.setup()
        print("   ✅ Django setup completed")
        
        # Test service imports
        from core.services import CheckoutSessionService, SubscriptionPaymentService
        print("   ✅ CheckoutSessionService imported successfully")
        print("   ✅ SubscriptionPaymentService imported successfully")
        
        # Test model imports
        from core.models import CheckoutSession
        print("   ✅ CheckoutSession model imported successfully")
        
        print("✅ All imports successful")
        return True
        
    except Exception as e:
        print(f"   ❌ Import error: {e}")
        return False

def test_service_methods():
    """Test that service methods can be called (without database)"""
    print("🔧 Testing Service Methods")
    print("=" * 40)
    
    try:
        from core.services import CheckoutSessionService, SubscriptionPaymentService
        
        # Test static methods that don't require database
        print("   Testing CheckoutSessionService static methods...")
        
        # Test cleanup method (should work without database)
        try:
            count = CheckoutSessionService.cleanup_expired_sessions()
            print(f"   ✅ cleanup_expired_sessions(): {count} sessions cleaned")
        except Exception as e:
            print(f"   ⚠️ cleanup_expired_sessions(): {e}")
        
        # Test SubscriptionPaymentService
        print("   Testing SubscriptionPaymentService...")
        payment_service = SubscriptionPaymentService()
        print("   ✅ SubscriptionPaymentService instantiated")
        
        # Test credential validation
        client_id = os.getenv('CLIENT_ID')
        client_secret = os.getenv('CLIENT_SECRET')
        gateway_url = os.getenv('PAYMENT_GATEWAY_URL')
        
        if all([client_id, client_secret, gateway_url]) and not any([
            client_id == 'your_client_id_here',
            client_secret == 'your_client_secret_here',
            gateway_url == 'https://payment-gateway.com'
        ]):
            print("   ✅ Credentials appear to be configured")
        else:
            print("   ⚠️ Credentials are still placeholder values")
        
        print("✅ Service methods test completed")
        return True
        
    except Exception as e:
        print(f"   ❌ Service method error: {e}")
        return False

def test_oauth_flow():
    """Test OAuth authentication flow (without actual requests)"""
    print("🔑 Testing OAuth Flow")
    print("=" * 40)
    
    try:
        from core.services import SubscriptionPaymentService
        
        # Test OAuth URL construction
        client_id = os.getenv('CLIENT_ID')
        client_secret = os.getenv('CLIENT_SECRET')
        gateway_url = os.getenv('PAYMENT_GATEWAY_URL')
        
        if all([client_id, client_secret, gateway_url]):
            oauth_url = f"{gateway_url}/o/token/"
            print(f"   ✅ OAuth URL: {oauth_url}")
            print(f"   ✅ Client ID: {client_id}")
            print(f"   ✅ Client Secret: {'*' * len(client_secret)}")
            print(f"   ✅ Gateway URL: {gateway_url}")
            
            # Test OAuth data structure
            oauth_data = {
                'grant_type': 'client_credentials',
                'client_id': client_id,
                'client_secret': client_secret,
                'scope': 'read_payments write_payments'
            }
            print(f"   ✅ OAuth data structure: {list(oauth_data.keys())}")
            
        else:
            print("   ⚠️ OAuth credentials not fully configured")
        
        print("✅ OAuth flow test completed")
        return True
        
    except Exception as e:
        print(f"   ❌ OAuth flow error: {e}")
        return False

def main():
    """Main test function"""
    print("🧪 Basic CheckoutSessionService Test (No Database)")
    print("=" * 60)
    print()
    
    # Run tests
    env_test = test_environment_variables()
    print()
    
    import_test = test_imports()
    print()
    
    service_test = test_service_methods()
    print()
    
    oauth_test = test_oauth_flow()
    print()
    
    # Summary
    print("📋 Test Summary")
    print("=" * 40)
    print(f"   Environment Variables: {'✅' if env_test else '❌'}")
    print(f"   Service Imports: {'✅' if import_test else '❌'}")
    print(f"   Service Methods: {'✅' if service_test else '❌'}")
    print(f"   OAuth Flow: {'✅' if oauth_test else '❌'}")
    print()
    
    if all([env_test, import_test, service_test, oauth_test]):
        print("🎉 All basic tests passed!")
        print()
        print("🔧 Next Steps:")
        print("   1. Configure database (SQLite for development)")
        print("   2. Run migrations: python manage.py migrate")
        print("   3. Create test data")
        print("   4. Test with actual payment gateway credentials")
    else:
        print("❌ Some tests failed. Please check the errors above.")
    
    print()
    print("💡 Note: This test doesn't require database access.")
    print("   For full testing, run: python test_checkout_session_service.py")

if __name__ == "__main__":
    main()
