#!/usr/bin/env python3
"""
Test the smart conversion logic with different scenarios
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from inventory.models import MedicineFormulation, UnitConversion, Unit
from inventory.serializers import POSFormulationSerializer
from django.test import RequestFactory
from django.contrib.auth import get_user_model

User = get_user_model()

def test_smart_conversion():
    """Test the smart conversion logic"""
    
    print("🧪 Testing Smart Conversion Logic")
    print("=" * 50)
    
    # Get a formulation with conversions
    formulation = MedicineFormulation.objects.filter(
        unit_prices__unit__symbol='PACK'
    ).first()
    
    if not formulation:
        print("❌ No formulations with PACK units found")
        return
    
    print(f"📦 Testing with: {formulation}")
    print(f"   Base Unit: {formulation.base_unit.symbol}")
    print(f"   Pack Size: {formulation.pack_size}")
    
    # Check conversions
    conversions = UnitConversion.objects.filter(formulation=formulation)
    print(f"\n🔄 Available Conversions:")
    for conv in conversions:
        print(f"   {conv.from_unit.symbol} → {conv.to_unit.symbol}: factor = {conv.factor}")
    
    # Test the conversion logic
    factory = RequestFactory()
    request = factory.get('/')
    try:
        user = User.objects.first()
        request.user = user
    except:
        request.user = None
    
    serializer = POSFormulationSerializer(formulation, context={'request': request})
    available_stock_base = serializer.get_available_stock(formulation)
    
    print(f"\n📊 Available Stock (Base): {available_stock_base}")
    
    # Test each unit
    for unit_price in formulation.unit_prices.filter(is_active=True):
        unit = unit_price.unit
        print(f"\n🧮 Testing Unit: {unit.symbol}")
        
        # Manual calculation for verification
        stock_in_unit = serializer._calculate_stock_for_unit(formulation, unit, available_stock_base)
        print(f"   Calculated Stock: {stock_in_unit}")
        
        # Explain the logic
        if unit == formulation.base_unit:
            print(f"   ✅ Same as base unit")
        else:
            # Check if there's a conversion
            direct_conv = UnitConversion.objects.filter(
                formulation=formulation,
                from_unit=formulation.base_unit,
                to_unit=unit
            ).first()
            
            reverse_conv = UnitConversion.objects.filter(
                formulation=formulation,
                from_unit=unit,
                to_unit=formulation.base_unit
            ).first()
            
            if direct_conv:
                print(f"   🔄 Direct conversion: {formulation.base_unit.symbol} → {unit.symbol}")
                print(f"      Factor: {direct_conv.factor}")
                if direct_conv.factor > 1:
                    expected = int(available_stock_base * direct_conv.factor)
                    print(f"      Logic: {available_stock_base} × {direct_conv.factor} = {expected}")
                else:
                    expected = int(available_stock_base / direct_conv.factor)
                    print(f"      Logic: {available_stock_base} ÷ {direct_conv.factor} = {expected}")
            elif reverse_conv:
                print(f"   🔄 Reverse conversion: {unit.symbol} → {formulation.base_unit.symbol}")
                print(f"      Factor: {reverse_conv.factor}")
                if reverse_conv.factor > 1:
                    expected = int(available_stock_base / reverse_conv.factor)
                    print(f"      Logic: {available_stock_base} ÷ {reverse_conv.factor} = {expected}")
                else:
                    expected = int(available_stock_base * reverse_conv.factor)
                    print(f"      Logic: {available_stock_base} × {reverse_conv.factor} = {expected}")
            else:
                print(f"   🔄 No conversion found, using pack_size fallback")
                if hasattr(formulation, 'pack_size') and formulation.pack_size > 0:
                    if unit.symbol.upper() in ['PACK', 'BOTTLE', 'BOX']:
                        expected = int(available_stock_base / formulation.pack_size)
                        print(f"      Logic: {available_stock_base} ÷ {formulation.pack_size} = {expected}")
                    else:
                        expected = available_stock_base
                        print(f"      Logic: Using base stock = {expected}")
                else:
                    expected = available_stock_base
                    print(f"      Logic: No pack_size, using base stock = {expected}")
            
            # Verify the calculation
            if stock_in_unit == expected:
                print(f"   ✅ MATCH! Expected {expected}, got {stock_in_unit}")
            else:
                print(f"   ❌ MISMATCH! Expected {expected}, got {stock_in_unit}")

def test_edge_cases():
    """Test edge cases with different conversion scenarios"""
    
    print(f"\n{'='*60}")
    print("🧪 Testing Edge Cases")
    print("=" * 60)
    
    # Test formulations with different conversion setups
    formulations = MedicineFormulation.objects.all()[:3]
    
    for formulation in formulations:
        print(f"\n📦 Formulation: {formulation}")
        print(f"   Base Unit: {formulation.base_unit.symbol}")
        
        conversions = UnitConversion.objects.filter(formulation=formulation)
        print(f"   Conversions: {conversions.count()}")
        for conv in conversions:
            print(f"      {conv.from_unit.symbol} → {conv.to_unit.symbol}: {conv.factor}")
        
        # Test the conversion
        factory = RequestFactory()
        request = factory.get('/')
        try:
            user = User.objects.first()
            request.user = user
        except:
            request.user = None
        
        serializer = POSFormulationSerializer(formulation, context={'request': request})
        stock_per_unit = serializer.get_stock_per_unit(formulation)
        
        print(f"   Stock Per Unit:")
        for unit_symbol, stock_info in stock_per_unit.items():
            print(f"      {unit_symbol}: {stock_info['quantity']} units")

if __name__ == "__main__":
    test_smart_conversion()
    test_edge_cases()
