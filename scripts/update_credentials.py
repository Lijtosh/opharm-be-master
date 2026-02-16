#!/usr/bin/env python3
"""
Script to update payment gateway credentials in .env file
"""
import os
import re
from pathlib import Path

def update_env_credentials():
    """Update payment gateway credentials in .env file"""
    print("🔐 Payment Gateway Credentials Update Tool")
    print("=" * 50)
    
    env_file = Path('.env')
    
    if not env_file.exists():
        print("❌ .env file not found. Please create it first using: cp env_template.txt .env")
        return
    
    print("📝 Please enter the credentials provided by the payment gateway service:")
    print()
    
    # Get credentials from user
    client_id = input("Enter CLIENT_ID: ").strip()
    client_secret = input("Enter CLIENT_SECRET: ").strip()
    payment_gateway_url = input("Enter PAYMENT_GATEWAY_URL: ").strip()
    webhook_secret_key = input("Enter WEBHOOK_SECRET_KEY: ").strip()
    
    # Validate inputs
    if not all([client_id, client_secret, payment_gateway_url, webhook_secret_key]):
        print("❌ All credentials are required. Please try again.")
        return
    
    # Read current .env file
    try:
        with open(env_file, 'r') as f:
            content = f.read()
    except Exception as e:
        print(f"❌ Error reading .env file: {e}")
        return
    
    # Update credentials
    updates = {
        'CLIENT_ID': client_id,
        'CLIENT_SECRET': client_secret,
        'PAYMENT_GATEWAY_URL': payment_gateway_url,
        'WEBHOOK_SECRET_KEY': webhook_secret_key
    }
    
    # Apply updates
    for key, value in updates.items():
        # Use regex to replace the value while keeping the key
        pattern = rf'^{key}=.*$'
        replacement = f'{key}={value}'
        
        if re.search(pattern, content, re.MULTILINE):
            content = re.sub(pattern, replacement, content, flags=re.MULTILINE)
        else:
            # If key doesn't exist, add it
            content += f'\n{key}={value}'
    
    # Write updated content back to .env file
    try:
        with open(env_file, 'w') as f:
            f.write(content)
        print("✅ Credentials updated successfully!")
        print()
        print("📋 Updated credentials:")
        print(f"   CLIENT_ID: {client_id}")
        print(f"   CLIENT_SECRET: {'*' * len(client_secret)}")
        print(f"   PAYMENT_GATEWAY_URL: {payment_gateway_url}")
        print(f"   WEBHOOK_SECRET_KEY: {'*' * len(webhook_secret_key)}")
        print()
        print("🔧 Next steps:")
        print("   1. Test the credentials with: python test_checkout_session_service.py")
        print("   2. Implement API endpoints")
        print("   3. Deploy your microservice")
        
    except Exception as e:
        print(f"❌ Error writing to .env file: {e}")

def show_current_credentials():
    """Show current credentials (masked)"""
    env_file = Path('.env')
    
    if not env_file.exists():
        print("❌ .env file not found")
        return
    
    try:
        with open(env_file, 'r') as f:
            content = f.read()
        
        print("📋 Current credentials in .env file:")
        print("=" * 40)
        
        credentials = ['CLIENT_ID', 'CLIENT_SECRET', 'PAYMENT_GATEWAY_URL', 'WEBHOOK_SECRET_KEY']
        
        for credential in credentials:
            pattern = rf'^{credential}=(.*)$'
            match = re.search(pattern, content, re.MULTILINE)
            
            if match:
                value = match.group(1)
                if credential in ['CLIENT_SECRET', 'WEBHOOK_SECRET_KEY']:
                    # Mask sensitive values
                    masked_value = '*' * len(value) if value != 'your_client_secret_here' and value != 'your_webhook_secret_key_here' else value
                    print(f"   {credential}: {masked_value}")
                else:
                    print(f"   {credential}: {value}")
            else:
                print(f"   {credential}: Not set")
        
        print()
        
    except Exception as e:
        print(f"❌ Error reading .env file: {e}")

def main():
    """Main function"""
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'show':
        show_current_credentials()
    else:
        update_env_credentials()

if __name__ == "__main__":
    main()
