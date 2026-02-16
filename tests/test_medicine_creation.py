#!/usr/bin/env python3
"""
Test script to demonstrate medicine creation with automatic tenant assignment.
This script shows how to create medicines using the API with tenant automatically set.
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

def create_medicine(name, description, token):
    """Create a medicine using the API"""
    url = f"{API_BASE}/inventory/medicines/"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    }
    data = {
        "name": name,
        "description": description
    }
    
    response = requests.post(url, headers=headers, json=data)
    return response

def list_medicines(token):
    """List all medicines for the current tenant"""
    url = f"{API_BASE}/inventory/medicines/"
    headers = {
        "Authorization": f"Bearer {token}"
    }
    
    response = requests.get(url, headers=headers)
    return response

def create_formulation(medicine_id, strength, form, manufacturer, price_per_pack, pack_size, token):
    """Create a formulation using the API"""
    url = f"{API_BASE}/inventory/formulations/"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}"
    }
    data = {
        "medicine": medicine_id,
        "strength": strength,
        "form": form,
        "manufacturer": manufacturer,
        "price_per_pack": price_per_pack,
        "pack_size": pack_size,
        "is_tax_inclusive": True,
        "tax_rate": "0.08",
        "is_prescription_required": False
    }
    
    response = requests.post(url, headers=headers, json=data)
    return response

def main():
    """Main function to demonstrate medicine and formulation creation"""
    print("=== Medicine Creation Test ===\n")
    
    # Get authentication token
    token = get_auth_token()
    
    # Example medicines to create
    medicines_to_create = [
        {
            "name": "Paracetamol",
            "description": "Pain reliever and fever reducer"
        },
        {
            "name": "Ibuprofen", 
            "description": "Anti-inflammatory medication"
        },
        {
            "name": "Amoxicillin",
            "description": "Antibiotic medication"
        },
        {
            "name": "Omeprazole",
            "description": "Proton pump inhibitor for acid reflux"
        }
    ]
    
    print("Creating medicines...")
    created_medicines = []
    
    for medicine_data in medicines_to_create:
        print(f"Creating medicine: {medicine_data['name']}")
        response = create_medicine(medicine_data['name'], medicine_data['description'], token)
        
        if response.status_code == 201:
            created_medicine = response.json()
            created_medicines.append(created_medicine)
            print(f"  ✓ Created: {created_medicine['name']} (ID: {created_medicine['id']})")
        else:
            print(f"  ✗ Failed: {response.status_code} - {response.text}")
    
    print("\nCreating formulations...")
    formulations_to_create = [
        {
            "strength": "500mg",
            "form": "Tablet",
            "manufacturer": "ABC Pharmaceuticals",
            "price_per_pack": "5.99",
            "pack_size": 20
        },
        {
            "strength": "400mg",
            "form": "Tablet", 
            "manufacturer": "HealthFirst Pharma",
            "price_per_pack": "4.50",
            "pack_size": 24
        },
        {
            "strength": "250mg",
            "form": "Capsule",
            "manufacturer": "MediCare Ltd",
            "price_per_pack": "8.75",
            "pack_size": 12
        }
    ]
    
    for i, formulation_data in enumerate(formulations_to_create):
        if i < len(created_medicines):
            medicine_id = created_medicines[i]['id']
            print(f"Creating formulation for {created_medicines[i]['name']}: {formulation_data['strength']} {formulation_data['form']}")
            
            response = create_formulation(
                medicine_id,
                formulation_data['strength'],
                formulation_data['form'],
                formulation_data['manufacturer'],
                formulation_data['price_per_pack'],
                formulation_data['pack_size'],
                token
            )
            
            if response.status_code == 201:
                created_formulation = response.json()
                print(f"  ✓ Created: {created_formulation['medicine_name']} {created_formulation['strength']} {created_formulation['form']}")
            else:
                print(f"  ✗ Failed: {response.status_code} - {response.text}")
    
    print("\nListing all medicines...")
    response = list_medicines(token)
    
    if response.status_code == 200:
        medicines = response.json()
        print(f"Found {len(medicines)} medicines:")
        for medicine in medicines:
            print(f"  - {medicine['name']} - {medicine['description']} (ID: {medicine['id']})")
    else:
        print(f"Failed to list medicines: {response.status_code} - {response.text}")

if __name__ == "__main__":
    main() 