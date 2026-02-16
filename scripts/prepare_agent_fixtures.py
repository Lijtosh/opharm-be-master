#!/usr/bin/env python3
"""
Script to prepare agent-specific fixture files for the migration command.
This script takes the existing converted fixture files and splits them by user_id
to create individual fixture files for each agent.
"""

import json
import os
from collections import defaultdict

def load_json_file(file_path):
    """Load JSON file safely"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"⚠️ File not found: {file_path}")
        return []
    except json.JSONDecodeError as e:
        print(f"❌ JSON decode error in {file_path}: {e}")
        return []

def save_json_file(data, file_path):
    """Save data to JSON file"""
    try:
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"✅ Saved {len(data)} records to {file_path}")
    except Exception as e:
        print(f"❌ Error saving {file_path}: {e}")

def split_data_by_user_id(data, user_field='user'):
    """Split data by user_id"""
    user_data = defaultdict(list)
    
    for item in data:
        # Handle different field names for user ID
        user_id = None
        if user_field in item.get('fields', {}):
            user_id = item['fields'][user_field]
        elif 'user' in item.get('fields', {}):
            user_id = item['fields']['user']
        elif 'store' in item.get('fields', {}):
            # For store-based data, we need to map store to user
            store_id = item['fields']['store']
            user_id = map_store_to_user(store_id)
        
        if user_id:
            user_data[user_id].append(item)
    
    return user_data

def map_store_to_user(store_id):
    """Map store ID to user ID based on our analysis"""
    # This mapping is based on our previous analysis
    store_to_user_mapping = {
        1: 25,   # Store 1 -> User 25
        2: 34,   # Store 2 -> User 34  
        3: 38,   # Store 3 -> User 38
        4: 41,   # Store 4 -> User 41
        5: 49,   # Store 5 -> User 49
        6: 51,   # Store 6 -> User 51
    }
    return store_to_user_mapping.get(store_id)

def prepare_medicines_fixtures():
    """Prepare medicines fixtures by user"""
    print("📦 Preparing medicines fixtures...")
    
    medicines_data = load_json_file('fixtures/medicines_split.json')
    if not medicines_data:
        return
    
    user_medicines = split_data_by_user_id(medicines_data, 'user')
    
    for user_id, medicines in user_medicines.items():
        if user_id in [25, 34, 38, 41, 49, 51]:  # Only active agents
            # Update medicines to include tenant field (will be set during migration)
            for medicine in medicines:
                if 'fields' in medicine:
                    # Remove any existing tenant field and let it be set during migration
                    medicine['fields'].pop('tenant', None)
            
            file_path = f'fixtures/medicines_user_{user_id}.json'
            save_json_file(medicines, file_path)

def prepare_formulations_fixtures():
    """Prepare formulations fixtures by user"""
    print("💊 Preparing formulations fixtures...")
    
    formulations_data = load_json_file('fixtures/formulations_split.json')
    if not formulations_data:
        return
    
    # Formulations are linked to medicines, so we need to map through medicines
    medicines_data = load_json_file('fixtures/medicines_split.json')
    medicine_to_user = {}
    
    for medicine in medicines_data:
        if 'user' in medicine.get('fields', {}):
            medicine_to_user[medicine['pk']] = medicine['fields']['user']
    
    user_formulations = defaultdict(list)
    
    for formulation in formulations_data:
        medicine_id = formulation['fields'].get('medicine')
        if medicine_id in medicine_to_user:
            user_id = medicine_to_user[medicine_id]
            user_formulations[user_id].append(formulation)
    
    for user_id, formulations in user_formulations.items():
        if user_id in [25, 34, 38, 41, 49, 51]:  # Only active agents
            file_path = f'fixtures/formulations_user_{user_id}.json'
            save_json_file(formulations, file_path)

def prepare_inventory_batches_fixtures():
    """Prepare inventory batches fixtures by user"""
    print("📦 Preparing inventory batches fixtures...")
    
    batches_data = load_json_file('fixtures/inventory_batches.json')
    if not batches_data:
        return
    
    user_batches = split_data_by_user_id(batches_data, 'store')
    
    for user_id, batches in user_batches.items():
        if user_id in [25, 34, 38, 41, 49, 51]:  # Only active agents
            file_path = f'fixtures/inventory_batches_user_{user_id}.json'
            save_json_file(batches, file_path)

def prepare_sales_fixtures():
    """Prepare sales fixtures by user"""
    print("💰 Preparing sales fixtures...")
    
    sales_data = load_json_file('fixtures/sales_converted.json')
    if not sales_data:
        return
    
    user_sales = split_data_by_user_id(sales_data, 'user')
    
    for user_id, sales in user_sales.items():
        if user_id in [25, 34, 38, 41, 49, 51]:  # Only active agents
            file_path = f'fixtures/sales_user_{user_id}.json'
            save_json_file(sales, file_path)

def prepare_sale_items_fixtures():
    """Prepare sale items fixtures by user"""
    print("🛒 Preparing sale items fixtures...")
    
    sale_items_data = load_json_file('fixtures/sale_items_converted.json')
    if not sale_items_data:
        return
    
    # Sale items are linked to sales, so we need to map through sales
    sales_data = load_json_file('fixtures/sales_converted.json')
    sale_to_user = {}
    
    for sale in sales_data:
        if 'user' in sale.get('fields', {}):
            sale_to_user[sale['pk']] = sale['fields']['user']
    
    user_sale_items = defaultdict(list)
    
    for sale_item in sale_items_data:
        sale_id = sale_item['fields'].get('sale')
        if sale_id in sale_to_user:
            user_id = sale_to_user[sale_id]
            user_sale_items[user_id].append(sale_item)
    
    for user_id, sale_items in user_sale_items.items():
        if user_id in [25, 34, 38, 41, 49, 51]:  # Only active agents
            file_path = f'fixtures/sale_items_user_{user_id}.json'
            save_json_file(sale_items, file_path)

def prepare_suppliers_fixtures():
    """Prepare suppliers fixtures by user"""
    print("🏢 Preparing suppliers fixtures...")
    
    suppliers_data = load_json_file('fixtures/suppliers.json')
    if not suppliers_data:
        return
    
    user_suppliers = split_data_by_user_id(suppliers_data, 'user')
    
    for user_id, suppliers in user_suppliers.items():
        if user_id in [25, 34, 38, 41, 49, 51]:  # Only active agents
            file_path = f'fixtures/suppliers_user_{user_id}.json'
            save_json_file(suppliers, file_path)

def prepare_purchase_orders_fixtures():
    """Prepare purchase orders fixtures by user"""
    print("📋 Preparing purchase orders fixtures...")
    
    purchase_orders_data = load_json_file('fixtures/purchase_orders_converted.json')
    if not purchase_orders_data:
        return
    
    user_purchase_orders = split_data_by_user_id(purchase_orders_data, 'store')
    
    for user_id, purchase_orders in user_purchase_orders.items():
        if user_id in [25, 34, 38, 41, 49, 51]:  # Only active agents
            file_path = f'fixtures/purchase_orders_user_{user_id}.json'
            save_json_file(purchase_orders, file_path)

def prepare_purchase_order_items_fixtures():
    """Prepare purchase order items fixtures by user"""
    print("📦 Preparing purchase order items fixtures...")
    
    purchase_order_items_data = load_json_file('fixtures/purchase_order_items_converted.json')
    if not purchase_order_items_data:
        return
    
    # Purchase order items are linked to purchase orders, so we need to map through purchase orders
    purchase_orders_data = load_json_file('fixtures/purchase_orders_converted.json')
    po_to_user = {}
    
    for po in purchase_orders_data:
        if 'store' in po.get('fields', {}):
            store_id = po['fields']['store']
            user_id = map_store_to_user(store_id)
            if user_id:
                po_to_user[po['pk']] = user_id
    
    user_po_items = defaultdict(list)
    
    for po_item in purchase_order_items_data:
        po_id = po_item['fields'].get('purchase_order')
        if po_id in po_to_user:
            user_id = po_to_user[po_id]
            user_po_items[user_id].append(po_item)
    
    for user_id, po_items in user_po_items.items():
        if user_id in [25, 34, 38, 41, 49, 51]:  # Only active agents
            file_path = f'fixtures/purchase_order_items_user_{user_id}.json'
            save_json_file(po_items, file_path)

def prepare_payments_fixtures():
    """Prepare payments fixtures by user"""
    print("💳 Preparing payments fixtures...")
    
    payments_data = load_json_file('fixtures/payments_converted.json')
    if not payments_data:
        return
    
    # Payments are linked to sales, so we need to map through sales
    sales_data = load_json_file('fixtures/sales_converted.json')
    sale_to_user = {}
    
    for sale in sales_data:
        if 'user' in sale.get('fields', {}):
            sale_to_user[sale['pk']] = sale['fields']['user']
    
    user_payments = defaultdict(list)
    
    for payment in payments_data:
        sale_id = payment['fields'].get('sale')
        if sale_id in sale_to_user:
            user_id = sale_to_user[sale_id]
            user_payments[user_id].append(payment)
    
    for user_id, payments in user_payments.items():
        if user_id in [25, 34, 38, 41, 49, 51]:  # Only active agents
            file_path = f'fixtures/payments_user_{user_id}.json'
            save_json_file(payments, file_path)

def prepare_unit_prices_fixtures():
    """Prepare unit prices fixtures by user"""
    print("💰 Preparing unit prices fixtures...")
    
    unit_prices_data = load_json_file('fixtures/formulation_unit_prices.json')
    if not unit_prices_data:
        return
    
    # Unit prices are linked to formulations, so we need to map through formulations and medicines
    formulations_data = load_json_file('fixtures/formulations_split.json')
    medicines_data = load_json_file('fixtures/medicines_split.json')
    
    # Create mapping from formulation to user
    formulation_to_user = {}
    medicine_to_user = {}
    
    for medicine in medicines_data:
        if 'user' in medicine.get('fields', {}):
            medicine_to_user[medicine['pk']] = medicine['fields']['user']
    
    for formulation in formulations_data:
        medicine_id = formulation['fields'].get('medicine')
        if medicine_id in medicine_to_user:
            formulation_to_user[formulation['pk']] = medicine_to_user[medicine_id]
    
    user_unit_prices = defaultdict(list)
    
    for unit_price in unit_prices_data:
        formulation_id = unit_price['fields'].get('formulation')
        if formulation_id in formulation_to_user:
            user_id = formulation_to_user[formulation_id]
            user_unit_prices[user_id].append(unit_price)
    
    for user_id, unit_prices in user_unit_prices.items():
        if user_id in [25, 34, 38, 41, 49, 51]:  # Only active agents
            file_path = f'fixtures/unit_prices_user_{user_id}.json'
            save_json_file(unit_prices, file_path)

def prepare_unit_conversions_fixtures():
    """Prepare unit conversions fixtures by user"""
    print("🔄 Preparing unit conversions fixtures...")
    
    unit_conversions_data = load_json_file('fixtures/unit_conversions.json')
    if not unit_conversions_data:
        return
    
    # Unit conversions are linked to formulations, so we need to map through formulations and medicines
    formulations_data = load_json_file('fixtures/formulations_split.json')
    medicines_data = load_json_file('fixtures/medicines_split.json')
    
    # Create mapping from formulation to user
    formulation_to_user = {}
    medicine_to_user = {}
    
    for medicine in medicines_data:
        if 'user' in medicine.get('fields', {}):
            medicine_to_user[medicine['pk']] = medicine['fields']['user']
    
    for formulation in formulations_data:
        medicine_id = formulation['fields'].get('medicine')
        if medicine_id in medicine_to_user:
            formulation_to_user[formulation['pk']] = medicine_to_user[medicine_id]
    
    user_unit_conversions = defaultdict(list)
    
    for unit_conversion in unit_conversions_data:
        formulation_id = unit_conversion['fields'].get('formulation')
        if formulation_id in formulation_to_user:
            user_id = formulation_to_user[formulation_id]
            user_unit_conversions[user_id].append(unit_conversion)
    
    for user_id, unit_conversions in user_unit_conversions.items():
        if user_id in [25, 34, 38, 41, 49, 51]:  # Only active agents
            file_path = f'fixtures/unit_conversions_user_{user_id}.json'
            save_json_file(unit_conversions, file_path)

def prepare_categories_fixtures():
    """Prepare categories fixtures - these will be shared across all tenants"""
    print("📂 Preparing categories fixtures...")
    
    categories_data = load_json_file('fixtures/categories.json')
    if not categories_data:
        print("⚠️ No categories data found")
        return
    
    # Categories are shared master data, so we save them as-is
    # The tenant field will be set during migration
    for category in categories_data:
        if 'fields' in category:
            # Remove any existing tenant field and let it be set during migration
            category['fields'].pop('tenant', None)
    
    save_json_file(categories_data, 'fixtures/categories.json')
    print(f"✅ Prepared {len(categories_data)} categories")

def prepare_units_fixtures():
    """Prepare units fixtures - these will be shared across all tenants"""
    print("📏 Preparing units fixtures...")
    
    units_data = load_json_file('fixtures/units.json')
    if not units_data:
        print("⚠️ No units data found")
        return
    
    # Units are shared master data, so we save them as-is
    # The tenant field will be set during migration
    for unit in units_data:
        if 'fields' in unit:
            # Remove any existing tenant field and let it be set during migration
            unit['fields'].pop('tenant', None)
    
    save_json_file(units_data, 'fixtures/units.json')
    print(f"✅ Prepared {len(units_data)} units")

def main():
    """Main function to prepare all agent-specific fixtures"""
    print("🚀 Starting preparation of agent-specific fixtures...")
    print("="*60)
    
    # Create fixtures directory if it doesn't exist
    os.makedirs('fixtures', exist_ok=True)
    
    # Prepare master data fixtures first
    prepare_categories_fixtures()
    prepare_units_fixtures()
    
    # Prepare all fixture types
    prepare_medicines_fixtures()
    prepare_formulations_fixtures()
    prepare_inventory_batches_fixtures()
    prepare_sales_fixtures()
    prepare_sale_items_fixtures()
    prepare_suppliers_fixtures()
    prepare_purchase_orders_fixtures()
    prepare_purchase_order_items_fixtures()
    prepare_payments_fixtures()
    prepare_unit_prices_fixtures()
    prepare_unit_conversions_fixtures()
    
    print("="*60)
    print("✅ Agent-specific fixture preparation completed!")
    print("\n📁 Generated files for each agent:")
    
    active_agents = [25, 34, 38, 41, 49, 51]
    fixture_types = [
        'medicines', 'formulations', 'inventory_batches', 'sales', 
        'sale_items', 'suppliers', 'purchase_orders', 'purchase_order_items',
        'payments', 'unit_prices', 'unit_conversions'
    ]
    
    for user_id in active_agents:
        print(f"\n👤 User {user_id}:")
        for fixture_type in fixture_types:
            file_path = f'fixtures/{fixture_type}_user_{user_id}.json'
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    data = json.load(f)
                print(f"   - {fixture_type}: {len(data)} records")
            else:
                print(f"   - {fixture_type}: No data")

if __name__ == "__main__":
    main()
