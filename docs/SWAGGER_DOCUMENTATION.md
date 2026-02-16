# Django YASG (Swagger) Documentation Setup

This document explains how to use and extend the Swagger documentation in your Pharmacy Management System.

## Overview

Django YASG (Yet Another Swagger Generator) has been integrated into your project to provide interactive API documentation. The documentation is automatically generated from your Django REST Framework views and serializers.

## Accessing the Documentation

Once your Django server is running, you can access the documentation at:

- **Swagger UI**: `http://localhost:8000/swagger/`
- **ReDoc**: `http://localhost:8000/redoc/`
- **JSON Schema**: `http://localhost:8000/swagger.json`
- **YAML Schema**: `http://localhost:8000/swagger.yaml`

## Installation

The required package has been added to `requirements.txt`:

```bash
pip install -r requirements.txt
```

## Configuration

### 1. Settings (`backend/settings/base.py`)

The `drf_yasg` app has been added to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    # ... other apps
    'drf_yasg',
    # ... your apps
]
```

### 2. URLs (`backend/urls.py`)

Swagger URLs have been configured in the main URL configuration:

```python
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

schema_view = get_schema_view(
    openapi.Info(
        title="Pharmacy Management System API",
        default_version='v1',
        description="API documentation for the Pharmacy Management System",
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="contact@pharmacy.com"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

urlpatterns = [
    # ... your API URLs

    # Swagger documentation URLs
    re_path(r'^swagger(?P<format>\.json|\.yaml)$', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    re_path(r'^swagger/$', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    re_path(r'^redoc/$', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
]
```

## Adding Documentation to Your Views

### 1. Function-Based Views

Use the `@swagger_auto_schema` decorator:

```python
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

@swagger_auto_schema(
    method='post',
    request_body=YourSerializer,
    responses={
        200: openapi.Response(
            description="Success response",
            examples={
                "application/json": {
                    "message": "Success",
                    "data": {}
                }
            }
        ),
        400: "Bad Request",
        401: "Unauthorized"
    },
    operation_description="Description of what this endpoint does"
)
@api_view(['POST'])
def your_view(request):
    # Your view logic here
    pass
```

### 2. Class-Based Views (ViewSets)

For ViewSets, you can document individual methods:

```python
class YourViewSet(viewsets.ModelViewSet):
    queryset = YourModel.objects.all()
    serializer_class = YourSerializer

    @swagger_auto_schema(
        responses={
            200: YourSerializer,
            400: "Bad Request"
        },
        operation_description="Create a new item"
    )
    def create(self, request):
        # Your create logic
        pass

    @swagger_auto_schema(
        responses={
            200: openapi.Response(
                description="Custom action completed",
                examples={
                    "application/json": {
                        "message": "Action completed successfully"
                    }
                }
            )
        },
        operation_description="Custom action description"
    )
    @action(detail=True, methods=['post'])
    def custom_action(self, request, pk=None):
        # Your custom action logic
        pass
```

### 3. Serializer Documentation

Your serializers are automatically documented, but you can enhance them:

```python
from rest_framework import serializers

class YourSerializer(serializers.ModelSerializer):
    class Meta:
        model = YourModel
        fields = '__all__'

    def to_representation(self, instance):
        # Custom representation logic
        return super().to_representation(instance)
```

## Best Practices

### 1. Consistent Response Format

Define consistent response formats:

```python
@swagger_auto_schema(
    responses={
        200: openapi.Response(
            description="Success",
            examples={
                "application/json": {
                    "success": True,
                    "data": {},
                    "message": "Operation completed successfully"
                }
            }
        ),
        400: openapi.Response(
            description="Bad Request",
            examples={
                "application/json": {
                    "success": False,
                    "errors": ["Error message"],
                    "message": "Validation failed"
                }
            }
        )
    }
)
```

### 2. Authentication Documentation

Document authentication requirements:

```python
@swagger_auto_schema(
    manual_parameters=[
        openapi.Parameter(
            'Authorization',
            openapi.IN_HEADER,
            description="Bearer token required",
            type=openapi.TYPE_STRING,
            required=True
        )
    ]
)
```

### 3. Query Parameters

Document query parameters:

```python
@swagger_auto_schema(
    manual_parameters=[
        openapi.Parameter(
            'page',
            openapi.IN_QUERY,
            description="Page number",
            type=openapi.TYPE_INTEGER,
            required=False
        ),
        openapi.Parameter(
            'search',
            openapi.IN_QUERY,
            description="Search term",
            type=openapi.TYPE_STRING,
            required=False
        )
    ]
)
```

## Customizing the Schema

### 1. Global Schema Configuration

You can customize the global schema in `urls.py`:

```python
schema_view = get_schema_view(
    openapi.Info(
        title="Your API Title",
        default_version='v1',
        description="Your API description",
        terms_of_service="https://your-terms.com/",
        contact=openapi.Contact(email="your-email@example.com"),
        license=openapi.License(name="Your License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
    patterns=urlpatterns,  # Include specific URL patterns
    generator_class='drf_yasg.generators.OpenAPISchemaGenerator',
)
```

### 2. Custom Schema Generator

For advanced customization, create a custom schema generator:

```python
from drf_yasg.generators import OpenAPISchemaGenerator

class CustomSchemaGenerator(OpenAPISchemaGenerator):
    def get_schema(self, request=None, public=False):
        schema = super().get_schema(request, public)
        # Custom modifications to schema
        return schema
```

## Security Documentation

### 1. OAuth2 Documentation

For OAuth2 authentication:

```python
schema_view = get_schema_view(
    openapi.Info(...),
    public=True,
    permission_classes=(permissions.AllowAny,),
    authentication_classes=[],
    generator_class='drf_yasg.generators.OpenAPISchemaGenerator',
)

# Add security definitions
schema_view.schema_generator.security_definitions = {
    'Bearer': {
        'type': 'apiKey',
        'name': 'Authorization',
        'in': 'header',
        'description': 'Bearer token authentication'
    }
}
```

## Testing the Documentation

1. Start your Django server:

   ```bash
   python manage.py runserver
   ```

2. Visit `http://localhost:8000/swagger/` to see the interactive documentation

3. Test your endpoints directly from the Swagger UI

## Troubleshooting

### Common Issues

1. **Missing imports**: Ensure `drf_yasg` is in `INSTALLED_APPS`
2. **URL conflicts**: Make sure Swagger URLs don't conflict with your API URLs
3. **Serializer issues**: Check that your serializers are properly defined
4. **Authentication**: Ensure authentication classes are properly configured

### Debug Mode

Enable debug mode to see detailed error messages:

```python
SWAGGER_SETTINGS = {
    'USE_SESSION_AUTH': False,
    'SECURITY_DEFINITIONS': {
        'Bearer': {
            'type': 'apiKey',
            'name': 'Authorization',
            'in': 'header'
        }
    },
    'VALIDATOR_URL': None,
}
```

## Next Steps

1. Add documentation to all your existing views
2. Customize the schema information for your specific use case
3. Add authentication documentation
4. Test all endpoints through the Swagger UI
5. Consider adding more detailed examples and descriptions

## Resources

- [Django YASG Documentation](https://drf-yasg.readthedocs.io/)
- [OpenAPI Specification](https://swagger.io/specification/)
- [Swagger UI](https://swagger.io/tools/swagger-ui/)
