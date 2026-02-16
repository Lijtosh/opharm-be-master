#!/usr/bin/env python3
"""
Test script for inventory endpoints
"""
import requests
import json
import uuid
from datetime import datetime, timedelta

# Configuration
API_BASE = "http://localhost:8002"
MOCK_AUTH_URL = "http://localhost:5001"

def get_auth_token():
    """Get authentication token from mock auth server"""
    response = requests.post(f"{MOCK_AUTH_URL}/login", json={
        "username": "admin@example.com",
        "password": "password123"
    })
    if response.status_code == 200:
        return response.json().get('access_token')
    return None

def test_inventory_endpoints():
    """Test the inventory endpoints"""
    print("Testing Inventory Endpoints...")
    
    # Get auth token
    token = get_auth_token()
    if not token:
        print("❌ Failed to get auth token")
        return
    
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json',
        'X-Store-Code': 'MAIN'  # Set store context
    }
    
    # Test 1: Create a medicine
    print("\n1. Testing Medicine Creation...")
    medicine_data = {
        "name": "Test Medicine",
        "description": "Test medicine for inventory testing"
    }
    
    response = requests.post(f"{API_BASE}/api/v1/inventory/medicines/", 
                           json=medicine_data, headers=headers)
    
    if response.status_code == 201:
        medicine = response.json()
        medicine_id = medicine['id']
        print(f"✅ Medicine created: {medicine['name']} (ID: {medicine_id})")
    else:
        print(f"❌ Failed to create medicine: {response.status_code} - {response.text}")
        return
    
    # Test 2: Create a unit
    print("\n2. Testing Unit Creation...")
    unit_data = {
        "name": "Tablet",
        "symbol": "tab"
    }
    
    response = requests.post(f"{API_BASE}/api/v1/inventory/units/", 
                           json=unit_data, headers=headers)
    
    if response.status_code == 201:
        unit = response.json()
        unit_id = unit['id']
        print(f"✅ Unit created: {unit['name']} (ID: {unit_id})")
    else:
        print(f"❌ Failed to create unit: {response.status_code} - {response.text}")
        return
    
    # Test 3: Create a formulation
    print("\n3. Testing Formulation Creation...")
    formulation_data = {
        "medicine": medicine_id,
        "strength": "500mg",
        "form": "Tablet",
        "manufacturer": "Test Pharma",
        "price_per_pack": "5.99",
        "pack_size": 20,
        "base_unit": unit_id,
        "is_tax_inclusive": True,
        "tax_rate": "0.08",
        "is_prescription_required": False
    }
    
    response = requests.post(f"{API_BASE}/api/v1/inventory/formulations/", 
                           json=formulation_data, headers=headers)
    
    if response.status_code == 201:
        formulation = response.json()
        formulation_id = formulation['id']
        print(f"✅ Formulation created: {formulation['medicine_name']} {formulation['strength']} {formulation['form']}")
    else:
        print(f"❌ Failed to create formulation: {response.status_code} - {response.text}")
        return
    
    # Test 4: Add initial inventory
    print("\n4. Testing Inventory Addition...")
    batch_data = {
        "formulation": formulation_id,
        "batch_number": f"BATCH-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "expiry_date": (datetime.now() + timedelta(days=365)).strftime('%Y-%m-%d'),
        "quantity": 100
    }
    
    response = requests.post(f"{API_BASE}/api/v1/inventory/batches/", 
                           json=batch_data, headers=headers)
    
    if response.status_code == 201:
        batch = response.json()
        batch_id = batch['id']
        print(f"✅ Batch created: {batch['batch_number']} with {batch['quantity']} units")
    else:
        print(f"❌ Failed to create batch: {response.status_code} - {response.text}")
        return
    
    # Test 5: Test stock deduction
    print("\n5. Testing Stock Deduction...")
    deduction_data = {
        "formulation": formulation_id,
        "quantity": 5,
        "reference_id": f"SALE-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "reason": "Test sale"
    }
    
    response = requests.post(f"{API_BASE}/api/v1/inventory/batches/deduct_stock/", 
                           json=deduction_data, headers=headers)
    
    if response.status_code == 200:
        deduction = response.json()
        print(f"✅ Stock deduction successful: {deduction['quantity_deducted']} units deducted")
        print(f"   Remaining stock: {deduction['remaining_stock']}")
    else:
        print(f"❌ Failed to deduct stock: {response.status_code} - {response.text}")
    
    # Test 6: Test stock adjustment
    print("\n6. Testing Stock Adjustment...")
    adjustment_data = {
        "batch_id": batch_id,
        "new_quantity": 90,
        "reason": "Manual adjustment for testing"
    }
    
    response = requests.post(f"{API_BASE}/api/v1/inventory/batches/adjust_stock/", 
                           json=adjustment_data, headers=headers)
    
    if response.status_code == 200:
        adjustment = response.json()
        print(f"✅ Stock adjustment successful: {adjustment['quantity_adjusted']} units adjusted")
        print(f"   New quantity: {adjustment['new_quantity']}")
    else:
        print(f"❌ Failed to adjust stock: {response.status_code} - {response.text}")
    
    # Test 7: Test stock transfer (if we have multiple stores)
    print("\n7. Testing Stock Transfer...")
    # Note: This would require multiple stores to be set up
    # For now, we'll just test the endpoint structure
    transfer_data = {
        "from_store_id": "550e8400-e29b-41d4-a716-446655440002",  # Main store
        "to_store_id": "550e8400-e29b-41d4-a716-446655440003",     # Branch store
        "formulation_id": formulation_id,
        "quantity": 10,
        "reason": "Test transfer"
    }
    
    response = requests.post(f"{API_BASE}/api/v1/inventory/batches/transfer_stock/", 
                           json=transfer_data, headers=headers)
    
    if response.status_code == 200:
        transfer = response.json()
        print(f"✅ Stock transfer successful: {transfer['items_transferred']} units transferred")
    elif response.status_code == 400:
        error = response.json()
        if "Insufficient stock" in error.get('error', ''):
            print("✅ Stock transfer validation working (insufficient stock)")
        else:
            print(f"❌ Stock transfer failed: {error}")
    else:
        print(f"❌ Failed to transfer stock: {response.status_code} - {response.text}")
    
    # Test 8: Check transaction history
    print("\n8. Testing Transaction History...")
    response = requests.get(f"{API_BASE}/api/v1/inventory/transactions/?formulation={formulation_id}", 
                          headers=headers)
    
    if response.status_code == 200:
        transactions = response.json()
        print(f"✅ Found {len(transactions.get('results', []))} transactions")
        for tx in transactions.get('results', [])[:3]:  # Show first 3
            print(f"   - {tx['transaction_type']}: {tx['quantity_delta']} units")
    else:
        print(f"❌ Failed to get transactions: {response.status_code} - {response.text}")
    
    print("\n🎉 Inventory endpoint testing completed!")

if __name__ == "__main__":
    test_inventory_endpoints() 