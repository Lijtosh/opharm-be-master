#!/usr/bin/env python3
"""
Test script to verify schema generation and show complete structure
"""
import yaml
import json

def test_schema_generation():
    print("🔍 Verifying Schema Generation for Profile Endpoint")
    print("=" * 60)
    
    try:
        # Load the generated schema
        with open('schema.yml', 'r') as file:
            schema = yaml.safe_load(file)
        
        # Check if profile endpoint exists
        profile_path = '/api/v1/user/profile/'
        if profile_path in schema['paths']:
            print(f"✅ Profile endpoint found: {profile_path}")
            
            # Get the profile endpoint definition
            profile_endpoint = schema['paths'][profile_path]
            
            # Check if GET method exists
            if 'get' in profile_endpoint:
                print("✅ GET method found")
                
                # Get the response schema
                responses = profile_endpoint['get']['responses']
                if '200' in responses:
                    response_200 = responses['200']
                    print("✅ 200 response found")
                    
                    # Get the schema reference
                    if 'content' in response_200 and 'application/json' in response_200['content']:
                        schema_ref = response_200['content']['application/json']['schema']['$ref']
                        print(f"✅ Schema reference: {schema_ref}")
                        
                        # Extract the schema name
                        schema_name = schema_ref.split('/')[-1]
                        print(f"✅ Schema name: {schema_name}")
                        
                        # Check if the schema exists in components
                        if 'components' in schema and 'schemas' in schema['components']:
                            schemas = schema['components']['schemas']
                            
                            if schema_name in schemas:
                                print(f"✅ Schema {schema_name} found in components")
                                
                                # Display the complete schema structure
                                print("\n📋 Complete Schema Structure:")
                                print("-" * 40)
                                display_schema_structure(schemas, schema_name, schemas, 0)
                                
                            else:
                                print(f"❌ Schema {schema_name} not found in components")
                        else:
                            print("❌ No components/schemas found")
                    else:
                        print("❌ No content/application/json found in 200 response")
                else:
                    print("❌ No 200 response found")
            else:
                print("❌ No GET method found")
        else:
            print(f"❌ Profile endpoint not found: {profile_path}")
            
    except FileNotFoundError:
        print("❌ schema.yml file not found. Run: python manage.py spectacular --file schema.yml")
    except Exception as e:
        print(f"❌ Error reading schema: {e}")

def display_schema_structure(schemas, schema_name, all_schemas, depth=0):
    """Recursively display schema structure"""
    indent = "  " * depth
    
    if schema_name not in all_schemas:
        print(f"{indent}❌ Schema {schema_name} not found")
        return
    
    schema = all_schemas[schema_name]
    
    if schema_name == 'UserProfileResponse':
        print(f"{indent}📄 {schema_name}:")
        print(f"{indent}  Type: {schema.get('type', 'N/A')}")
        
        if 'properties' in schema:
            print(f"{indent}  Properties:")
            for prop_name, prop_def in schema['properties'].items():
                print(f"{indent}    • {prop_name}:")
                
                if '$ref' in prop_def:
                    ref_name = prop_def['$ref'].split('/')[-1]
                    print(f"{indent}      ↳ References: {ref_name}")
                    display_schema_structure(schemas, ref_name, all_schemas, depth + 3)
                elif 'allOf' in prop_def:
                    for item in prop_def['allOf']:
                        if '$ref' in item:
                            ref_name = item['$ref'].split('/')[-1]
                            print(f"{indent}      ↳ References: {ref_name}")
                            display_schema_structure(schemas, ref_name, all_schemas, depth + 3)
                else:
                    print(f"{indent}      ↳ Type: {prop_def.get('type', 'N/A')}")
                    if 'description' in prop_def:
                        print(f"{indent}      ↳ Description: {prop_def['description']}")
    
    elif depth > 0:  # Only show details for referenced schemas
        print(f"{indent}📄 {schema_name}:")
        print(f"{indent}  Type: {schema.get('type', 'N/A')}")
        
        if 'properties' in schema:
            print(f"{indent}  Properties:")
            for prop_name, prop_def in schema['properties'].items():
                prop_type = prop_def.get('type', 'N/A')
                description = prop_def.get('description', '')
                print(f"{indent}    • {prop_name} ({prop_type}): {description}")
                
                # Handle nested references
                if '$ref' in prop_def:
                    ref_name = prop_def['$ref'].split('/')[-1]
                    if ref_name not in ['string', 'integer', 'boolean']:
                        display_schema_structure(schemas, ref_name, all_schemas, depth + 2)
                elif 'allOf' in prop_def:
                    for item in prop_def['allOf']:
                        if '$ref' in item:
                            ref_name = item['$ref'].split('/')[-1]
                            if ref_name not in ['string', 'integer', 'boolean']:
                                display_schema_structure(schemas, ref_name, all_schemas, depth + 2)

if __name__ == "__main__":
    test_schema_generation()
