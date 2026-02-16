#!/usr/bin/env python3
"""
Test script to verify stock per unit functionality
"""

import requests
import json
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8001"
MOCK_AUTH_URL = "http://localhost:8002"

def get_auth_token():
    """Get authentication token from mock auth server"""
    auth_data = {
        "email": "admin@test.com",
        "password": "testpass123"
    }
    
    response = requests.post(f"{MOCK_AUTH_URL}/auth/login", json=auth_data)
    if response.status_code == 200:
        return response.json().get('access_token')
    else:
        print(f"❌ Failed to get auth token: {response.status_code}")
        return None

def test_products_endpoint_with_stock_per_unit():
    """Test the products endpoint to verify stock per unit functionality"""
    
    # Get auth token
    token = get_auth_token()
    if not token:
        return False
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json',
        'X-Store-Code': 'TEST001'  # Set store context
    }
    
    # Test products endpoint
    url = f"{BASE_URL}/api/v1/products/"
    print(f"🔍 Testing: {url}")
    
    try:
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Products endpoint successful")
            print(f"📊 Found {data.get('count', 0)} products")
            
            # Check if results exist
            results = data.get('results', [])
            if results:
                # Examine first product
                first_product = results[0]
                print(f"\n📦 First Product: {first_product.get('medicine_name', 'Unknown')}")
                
                # Check for new stock_per_unit field
                stock_per_unit = first_product.get('stock_per_unit', {})
                if stock_per_unit:
                    print(f"✅ stock_per_unit field found with {len(stock_per_unit)} units")
                    
                    for unit_symbol, stock_info in stock_per_unit.items():
                        print(f"   📏 {unit_symbol}: {stock_info.get('quantity', 0)} units available")
                        print(f"      💰 Price: ${stock_info.get('sell_price', '0.00')}")
                        print(f"      ⚠️  Low stock: {stock_info.get('is_low_stock', False)}")
                        print(f"      ❌ Out of stock: {stock_info.get('is_out_of_stock', False)}")
                else:
                    print("❌ stock_per_unit field not found")
                
                # Check enhanced unit_details
                unit_details = first_product.get('unit_details', [])
                if unit_details:
                    print(f"\n📋 Unit Details (Enhanced):")
                    for unit in unit_details:
                        print(f"   📏 {unit.get('unit_symbol', 'unknown')}: {unit.get('available_stock', 0)} available")
                        print(f"      💰 Price: ${unit.get('sell_price', '0.00')}")
                        print(f"      ⚠️  Low stock: {unit.get('is_low_stock', False)}")
                        print(f"      ❌ Out of stock: {unit.get('is_out_of_stock', False)}")
                
                # Show comparison with base unit stock
                base_stock = first_product.get('available_stock', 0)
                print(f"\n🔍 Base Unit Stock: {base_stock}")
                print(f"📊 Stock per unit breakdown:")
                for unit_symbol, stock_info in stock_per_unit.items():
                    unit_stock = stock_info.get('quantity', 0)
                    print(f"   {unit_symbol}: {unit_stock} (from {base_stock} base units)")
                
                return True
            else:
                print("❌ No products found in response")
                return False
        else:
            print(f"❌ Products endpoint failed: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        return False

def test_stock_validation():
    """Test that stock validation works correctly with different units"""
    
    token = get_auth_token()
    if not token:
        return False
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json',
        'X-Store-Code': 'TEST001'
    }
    
    # First get products to see available stock
    url = f"{BASE_URL}/api/v1/products/"
    response = requests.get(url, headers=headers)
    
    if response.status_code != 200:
        print("❌ Cannot get products for stock validation test")
        return False
    
    products = response.json().get('results', [])
    if not products:
        print("❌ No products available for stock validation test")
        return False
    
    # Find a product with stock
    test_product = None
    for product in products:
        stock_per_unit = product.get('stock_per_unit', {})
        if stock_per_unit:
            for unit_symbol, stock_info in stock_per_unit.items():
                if stock_info.get('quantity', 0) > 0:
                    test_product = product
                    test_unit = unit_symbol
                    break
            if test_product:
                break
    
    if not test_product:
        print("❌ No products with stock available for validation test")
        return False
    
    print(f"\n🧪 Testing stock validation with {test_product.get('medicine_name')} ({test_unit})")
    
    # Try to create a sale with more than available stock
    stock_info = test_product['stock_per_unit'][test_unit]
    available_stock = stock_info.get('quantity', 0)
    unit_id = None
    
    # Find the unit ID
    for unit_detail in test_product.get('unit_details', []):
        if unit_detail.get('unit_symbol') == test_unit:
            unit_id = unit_detail.get('unit_id')
            break
    
    if not unit_id:
        print("❌ Cannot find unit ID for validation test")
        return False
    
    # Try to sell more than available
    sale_data = {
        "store": "550e8400-e29b-41d4-a716-446655440002",  # Test store ID
        "payment_method": "CASH",
        "amount_tendered": "100.00",
        "items": [
            {
                "formulation_id": test_product['id'],
                "unit_id": unit_id,
                "quantity": available_stock + 10  # Try to sell more than available
            }
        ]
    }
    
    sale_url = f"{BASE_URL}/api/v1/sales/"
    response = requests.post(sale_url, headers=headers, json=sale_data)
    
    if response.status_code == 400:
        error_data = response.json()
        if "insufficient stock" in error_data.get('error', '').lower():
            print(f"✅ Stock validation working correctly - prevented overselling")
            print(f"   Available: {available_stock} {test_unit}")
            print(f"   Attempted: {available_stock + 10} {test_unit}")
            print(f"   Error: {error_data.get('error')}")
            return True
        else:
            print(f"❌ Unexpected error: {error_data}")
            return False
    else:
        print(f"❌ Sale creation should have failed but got: {response.status_code}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Stock Per Unit Functionality")
    print("=" * 50)
    
    # Test 1: Verify stock_per_unit field exists and works
    print("\n1️⃣ Testing stock_per_unit field...")
    test1_success = test_products_endpoint_with_stock_per_unit()
    
    # Test 2: Verify stock validation prevents overselling
    print("\n2️⃣ Testing stock validation...")
    test2_success = test_stock_validation()
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Summary:")
    print(f"   Stock per unit field: {'✅ PASS' if test1_success else '❌ FAIL'}")
    print(f"   Stock validation: {'✅ PASS' if test2_success else '❌ FAIL'}")
    
    if test1_success and test2_success:
        print("\n🎉 All tests passed! Stock per unit functionality is working correctly.")
    else:
        print("\n⚠️  Some tests failed. Please check the implementation.")
