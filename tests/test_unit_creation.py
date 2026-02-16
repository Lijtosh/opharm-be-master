#!/usr/bin/env python3
"""
Test script to demonstrate unit creation with automatic tenant assignment.
This script shows how to create units using the API with tenant automatically set.
"""

import requests
import json
import os

# Configuration
BASE_URL = "http://localhost:8001"
API_BASE = f"{BASE_URL}/api"

def get_auth_token():
    """Get authentication token - you'll need to implement this based on your auth system"""
    # This is a placeholder - you'll need to implement actual authentication
    # For testing, you might use a test token or implement OAuth flow
    return "your_auth_token_here"

def create_unit(name, symbol, token):
    """Create a unit using the API"""
    url = f"{API_BASE}/inventory/units/"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    }
    data = {
        "name": name,
        "symbol": symbol
    }
    
    response = requests.post(url, headers=headers, json=data)
    return response

def list_units(token):
    """List all units for the current tenant"""
    url = f"{API_BASE}/inventory/units/"
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    response = requests.get(url, headers=headers)
    return response

def main():
    """Main function to demonstrate unit creation"""
    print("=== Unit Creation Test ===\n")
    
    # Get authentication token
    token = get_auth_token()
    
    # Example units to create
    units_to_create = [
        {"name": "Tablet", "symbol": "tab"},
        {"name": "Bottle", "symbol": "bot"},
        {"name": "Pack", "symbol": "pack"},
        {"name": "Milliliter", "symbol": "ml"},
        {"name": "Gram", "symbol": "g"},
        {"name": "Capsule", "symbol": "cap"},
        {"name": "Ampoule", "symbol": "amp"},
        {"name": "Vial", "symbol": "vial"}
    ]
    
    print("Creating units...")
    for unit_data in units_to_create:
        print(f"Creating unit: {unit_data['name']} ({unit_data['symbol']})")
        response = create_unit(unit_data['name'], unit_data['symbol'], token)
        
        if response.status_code == 201:
            created_unit = response.json()
            print(f"  ✓ Created: {created_unit['name']} (ID: {created_unit['id']})")
        else:
            print(f"  ✗ Failed: {response.status_code} - {response.text}")
    
    print("\nListing all units...")
    response = list_units(token)
    
    if response.status_code == 200:
        units = response.json()
        print(f"Found {len(units)} units:")
        for unit in units:
            print(f"  - {unit['name']} ({unit['symbol']}) - ID: {unit['id']}")
    else:
        print(f"Failed to list units: {response.status_code} - {response.text}")

if __name__ == "__main__":
    main() 