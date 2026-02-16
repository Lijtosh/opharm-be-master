from rest_framework import serializers

from core.services import SignupService
from .models import Tenant, Store, Role, SubscriptionPlan, TenantSubscription, SubscriptionPayment, CheckoutSession

class SignupSerializer(serializers.Serializer):
    business_name = serializers.CharField(max_length=255)
    owner_name = serializers.CharField(max_length=255)
    email = serializers.EmailField(required=False)
    phone = serializers.CharField(max_length=20, required=False)
    address = serializers.CharField(required=False)
    store_name = serializers.CharField(max_length=255, required=False)
    license_number = serializers.CharField(max_length=100, required=False)
    business_type = serializers.ChoiceField(
        choices=[
            ('pharmacy', 'Pharmacy'),
            ('clinic', 'Clinic'),
            ('hospital', 'Hospital'),
        ],
        default='pharmacy'
    )
    
    def validate(self, data):
        errors = SignupService.validate_signup_data(data)
        if errors:
            raise serializers.ValidationError(errors)
        return data

class UserProfileSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    central_id = serializers.UUIDField()
    email = serializers.EmailField()
    name = serializers.SerializerMethodField()
    role = serializers.CharField(source='role.display_name')
    tenant_id = serializers.UUIDField(source='tenant.id')
    tenant_name = serializers.CharField(source='tenant.name')
    
    def get_name(self, obj):
        """Get full name from first_name and last_name, or email if no name set"""
        if obj.first_name and obj.last_name:
            return f"{obj.first_name} {obj.last_name}"
        elif obj.first_name:
            return obj.first_name
        elif obj.last_name:
            return obj.last_name
        else:
            return obj.email

class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = '__all__'

class StoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Store
        fields = '__all__'

class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = '__all__'

class SubscriptionPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = SubscriptionPlan
        fields = [
            'id', 'name', 'tier', 'price_per_month', 'included_users', 'included_stores',
            'extra_user_price', 'extra_store_price', 'features', 'is_active', 'description'
        ]

class TenantSubscriptionSerializer(serializers.ModelSerializer):
    plan = SubscriptionPlanSerializer(read_only=True)
    plan_id = serializers.PrimaryKeyRelatedField(queryset=SubscriptionPlan.objects.all(), source='plan', write_only=True)
    tenant_name = serializers.CharField(source='tenant.name', read_only=True)

    class Meta:
        model = TenantSubscription
        fields = [
            'id', 'tenant', 'tenant_name', 'plan', 'plan_id', 'status', 'current_period_start',
            'current_period_end', 'users_limit', 'stores_limit', 'extra_users', 'extra_stores',
            'next_billing_date', 'last_payment_amount', 'last_payment_date', 'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'tenant_name', 'plan', 'status']

class SignupResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    tenant_id = serializers.UUIDField()
    user_id = serializers.UUIDField()
    store_id = serializers.UUIDField()
    user_role = serializers.CharField()
    subscription = TenantSubscriptionSerializer()
    tenant_info = serializers.DictField()

class SubscriptionPaymentSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source='tenant.name', read_only=True)
    subscription_id = serializers.UUIDField(source='subscription.id', read_only=True)

    class Meta:
        model = SubscriptionPayment
        fields = [
            'id', 'tenant', 'tenant_name', 'subscription', 'subscription_id', 'amount', 'currency',
            'status', 'payment_method', 'external_reference', 'paid_at', 'created_at', 'updated_at', 'notes'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'tenant_name', 'subscription_id']


class FlexiblePlanField(serializers.Field):
    """Custom field that accepts either UUID or plan name and converts to UUID"""
    
    def to_internal_value(self, data):
        """Convert plan_id to UUID string"""
        if not data:
            return data
        
        from .models import SubscriptionPlan
        import uuid
        
        # First, check if it's a valid UUID format
        try:
            # Try to parse as UUID
            uuid_obj = uuid.UUID(data)
            # If it's a valid UUID, try to find the plan
            try:
                plan = SubscriptionPlan.objects.get(id=uuid_obj, is_active=True)
                return str(plan.id)  # Return UUID as string
            except SubscriptionPlan.DoesNotExist:
                raise serializers.ValidationError(
                    f'Plan with ID "{data}" not found or inactive.'
                )
        except ValueError:
            # Not a valid UUID, try to find by name
            try:
                plan = SubscriptionPlan.objects.get(name__iexact=data, is_active=True)
                return str(plan.id)  # Return UUID as string
            except SubscriptionPlan.DoesNotExist:
                raise serializers.ValidationError(
                    f'Plan "{data}" not found or inactive. Please provide a valid plan ID or name.'
                )
    
    def to_representation(self, value):
        """Convert UUID back to string for serialization"""
        return str(value) if value else None

class CreateCheckoutSessionSerializer(serializers.Serializer):
    """Serializer for creating checkout sessions with flexible plan_id handling"""
    action_type = serializers.ChoiceField(choices=[('upgrade', 'Upgrade'), ('renewal', 'Renewal')])
    plan_id = FlexiblePlanField(required=False)  # Can be UUID or plan name
    billing_cycle = serializers.ChoiceField(choices=[('monthly', 'Monthly'), ('annual', 'Annual')], default='monthly')
    payment_method = serializers.CharField(default='stripe')
    auto_renew = serializers.BooleanField(default=True)
    coupon_code = serializers.CharField(required=False, allow_blank=True)
    renewal_type = serializers.CharField(default='standard')
    
    def validate(self, data):
        """Additional validation for the entire request"""
        action_type = data.get('action_type')
        plan_id = data.get('plan_id')
        
        # For upgrade action, plan_id is required
        if action_type == 'upgrade' and not plan_id:
            raise serializers.ValidationError({
                'plan_id': 'plan_id is required for upgrade action'
            })
        
        return data

class CheckoutSessionSerializer(serializers.ModelSerializer):
    tenant_name = serializers.CharField(source='tenant.name', read_only=True)
    subscription_id = serializers.UUIDField(source='subscription.id', read_only=True)
    plan_name = serializers.CharField(source='plan.name', read_only=True)
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = CheckoutSession
        fields = [
            'id', 'checkout_session_id', 'tenant', 'tenant_name', 'subscription', 'subscription_id',
            'action_type', 'plan', 'plan_name', 'amount', 'currency', 'status', 'payment_intent_id',
            'external_reference', 'expires_at', 'created_at', 'updated_at', 'metadata', 'is_expired'
        ]
        read_only_fields = [
            'id', 'checkout_session_id', 'tenant_name', 'subscription_id', 'plan_name',
            'created_at', 'updated_at', 'is_expired'
        ]