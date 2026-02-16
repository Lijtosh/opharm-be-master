#!/usr/bin/env python3
"""
Test script for Category API endpoints
"""
import requests
import json
import uuid

# API base URL
BASE_URL = "http://localhost:8001/api/inventory"

def test_category_endpoints():
    """Test Category CRUD operations"""
    
    # Test data
    category_data = {
        "name": "Pain Relief",
        "description": "Medications for pain management",
        "color": "#3B82F6",
        "is_active": True
    }
    
    print("Testing Category API endpoints...")
    
    # Test 1: Create a category
    print("\n1. Creating a category...")
    response = requests.post(f"{BASE_URL}/categories/", json=category_data)
    print(f"Status: {response.status_code}")
    if response.status_code == 201:
        category = response.json()
        category_id = category['id']
        print(f"Created category: {category['name']} (ID: {category_id})")
    else:
        print(f"Error: {response.text}")
        return
    
    # Test 2: List categories
    print("\n2. Listing categories...")
    response = requests.get(f"{BASE_URL}/categories/")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        categories = response.json()
        print(f"Found {categories['count']} categories")
        for cat in categories['results']:
            print(f"  - {cat['name']} ({cat['color']})")
    else:
        print(f"Error: {response.text}")
    
    # Test 3: Get specific category
    print(f"\n3. Getting category {category_id}...")
    response = requests.get(f"{BASE_URL}/categories/{category_id}/")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        category = response.json()
        print(f"Category: {category['name']} - {category['description']}")
    else:
        print(f"Error: {response.text}")
    
    # Test 4: Update category
    print(f"\n4. Updating category {category_id}...")
    update_data = {
        "name": "Pain Relief & Fever",
        "description": "Medications for pain and fever management",
        "color": "#EF4444"
    }
    response = requests.patch(f"{BASE_URL}/categories/{category_id}/", json=update_data)
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        category = response.json()
        print(f"Updated category: {category['name']} - {category['description']}")
    else:
        print(f"Error: {response.text}")
    
    # Test 5: Search categories
    print("\n5. Searching categories...")
    response = requests.get(f"{BASE_URL}/categories/?search=Pain")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        categories = response.json()
        print(f"Found {categories['count']} categories matching 'Pain'")
        for cat in categories['results']:
            print(f"  - {cat['name']}")
    else:
        print(f"Error: {response.text}")
    
    print("\nCategory API tests completed!")

def test_medicine_with_categories():
    """Test Medicine creation with categories"""
    
    print("\nTesting Medicine with Categories...")
    
    # First, create a category
    category_data = {
        "name": "Antibiotics",
        "description": "Medications for bacterial infections",
        "color": "#10B981",
        "is_active": True
    }
    
    response = requests.post(f"{BASE_URL}/categories/", json=category_data)
    if response.status_code == 201:
        category = response.json()
        category_id = category['id']
        print(f"Created category: {category['name']} (ID: {category_id})")
    else:
        print(f"Error creating category: {response.text}")
        return
    
    # Create medicine with category
    medicine_data = {
        "name": "Amoxicillin",
        "description": "Broad-spectrum antibiotic",
        "category_ids": [category_id]
    }
    
    print("\nCreating medicine with category...")
    response = requests.post(f"{BASE_URL}/medicines/", json=medicine_data)
    print(f"Status: {response.status_code}")
    if response.status_code == 201:
        medicine = response.json()
        print(f"Created medicine: {medicine['name']}")
        print(f"Categories: {[cat['name'] for cat in medicine['categories']]}")
    else:
        print(f"Error: {response.text}")
    
    # List medicines with category filter
    print(f"\nListing medicines in category {category_id}...")
    response = requests.get(f"{BASE_URL}/medicines/?category={category_id}")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        medicines = response.json()
        print(f"Found {medicines['count']} medicines in category")
        for med in medicines['results']:
            print(f"  - {med['name']}")
    else:
        print(f"Error: {response.text}")

if __name__ == "__main__":
    try:
        test_category_endpoints()
        test_medicine_with_categories()
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the server. Make sure the server is running on port 8001.")
    except Exception as e:
        print(f"Error: {e}")
