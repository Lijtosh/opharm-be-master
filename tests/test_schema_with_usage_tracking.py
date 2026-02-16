#!/usr/bin/env python3
"""
Test script to verify the usage tracking endpoint is properly documented in the schema
"""
import yaml
import json

def test_usage_tracking_schema():
    print("🔍 Verifying Usage Tracking Endpoint in Schema")
    print("=" * 60)
    
    try:
        # Load the generated schema
        with open('schema.yml', 'r') as file:
            schema = yaml.safe_load(file)
        
        # Check if usage tracking endpoint exists
        usage_path = '/api/v1/usage/tracking/'
        if usage_path in schema['paths']:
            print(f"✅ Usage tracking endpoint found: {usage_path}")
            
            # Get the endpoint definition
            usage_endpoint = schema['paths'][usage_path]
            
            # Check if GET method exists
            if 'get' in usage_endpoint:
                print("✅ GET method found")
                
                # Check description
                description = usage_endpoint['get'].get('description', '')
                print(f"✅ Description: {description}")
                
                # Check tags
                tags = usage_endpoint['get'].get('tags', [])
                print(f"✅ Tags: {tags}")
                
                # Check security
                security = usage_endpoint['get'].get('security', [])
                print(f"✅ Security: {security}")
                
                # Get the responses
                responses = usage_endpoint['get']['responses']
                
                # Check 200 response
                if '200' in responses:
                    response_200 = responses['200']
                    print("✅ 200 response found")
                    
                    # Check if schema reference exists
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
                                
                                # Display the schema structure
                                print("\n📋 Usage Tracking Schema Structure:")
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
                
                # Check error responses
                if '401' in responses:
                    print("✅ 401 response found")
                if '404' in responses:
                    print("✅ 404 response found")
                
                # Check examples
                if 'content' in response_200 and 'application/json' in response_200['content']:
                    examples = response_200['content']['application/json'].get('examples', {})
                    if examples:
                        print(f"✅ Examples found: {list(examples.keys())}")
                        
                        # Display example structure
                        for example_name, example_data in examples.items():
                            print(f"\n📖 Example: {example_name}")
                            print("-" * 30)
                            if 'value' in example_data:
                                example_value = example_data['value']
                                print("Structure:")
                                display_example_structure(example_value, 0)
                    else:
                        print("❌ No examples found")
                
            else:
                print("❌ No GET method found")
        else:
            print(f"❌ Usage tracking endpoint not found: {usage_path}")
            
    except FileNotFoundError:
        print("❌ schema.yml file not found. Run: python manage.py spectacular --file schema.yml")
    except Exception as e:
        print(f"❌ Error reading schema: {e}")

def display_schema_structure(schemas, schema_name, all_schemas, depth=0):
    """Display schema structure"""
    indent = "  " * depth
    
    if schema_name not in all_schemas:
        print(f"{indent}❌ Schema {schema_name} not found")
        return
    
    schema = all_schemas[schema_name]
    
    print(f"{indent}📄 {schema_name}:")
    print(f"{indent}  Type: {schema.get('type', 'N/A')}")
    
    if 'properties' in schema:
        print(f"{indent}  Properties:")
        for prop_name, prop_def in schema['properties'].items():
            prop_type = prop_def.get('type', 'N/A')
            description = prop_def.get('description', '')
            required = prop_def.get('required', False)
            nullable = prop_def.get('nullable', False)
            
            print(f"{indent}    • {prop_name} ({prop_type}){' [required]' if required else ''}{' [nullable]' if nullable else ''}")
            if description:
                print(f"{indent}      ↳ {description}")

def display_example_structure(data, depth=0):
    """Display example data structure"""
    indent = "  " * depth
    
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, (dict, list)):
                print(f"{indent}• {key}:")
                display_example_structure(value, depth + 1)
            else:
                print(f"{indent}• {key}: {value}")
    elif isinstance(data, list):
        for i, item in enumerate(data):
            print(f"{indent}• [{i}]:")
            display_example_structure(item, depth + 1)
    else:
        print(f"{indent}• {data}")

if __name__ == "__main__":
    test_usage_tracking_schema()
