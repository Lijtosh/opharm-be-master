from rest_framework import serializers
from .models import User, UserStore
from core.models import Role, Store
import uuid

class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ['code', 'display_name', 'is_active']

class UserStoreSerializer(serializers.ModelSerializer):
    store_name = serializers.CharField(source='store.name', read_only=True)
    store_address = serializers.CharField(source='store.address', read_only=True)
    
    class Meta:
        model = UserStore
        fields = ['store', 'store_name', 'store_address']

class UserSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source='role.display_name', read_only=True)
    stores = UserStoreSerializer(source='userstore_set', many=True, read_only=True)
    store_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = User
        fields = [
            'id', 'central_id', 'email', 'first_name', 'last_name', 'role', 'role_name',
            'is_active', 'stores', 'store_ids'
        ]
        read_only_fields = ['id', 'central_id']
    
    def create(self, validated_data):
        store_ids = validated_data.pop('store_ids', [])
        
        # Set tenant from current user
        validated_data['tenant'] = self.context['request'].user.tenant
        
        # Generate username if not provided
        if not validated_data.get('username'):
            email = validated_data.get('email', '')
            base_username = email.split('@')[0] if email else 'user'
            validated_data['username'] = f"{base_username}_{str(uuid.uuid4())[:8]}"
        
        user = User.objects.create(**validated_data)
        
        # Assign stores to user
        for store_id in store_ids:
            try:
                store = Store.objects.get(id=store_id, tenant=user.tenant)
                UserStore.objects.create(user=user, store=store)
            except Store.DoesNotExist:
                pass
        
        return user
    
    def update(self, instance, validated_data):
        store_ids = validated_data.pop('store_ids', None)
        
        # Update user fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update store assignments if provided
        if store_ids is not None:
            # Remove existing store assignments
            instance.userstore_set.all().delete()
            
            # Add new store assignments
            for store_id in store_ids:
                try:
                    store = Store.objects.get(id=store_id, tenant=instance.tenant)
                    UserStore.objects.create(user=instance, store=store)
                except Store.DoesNotExist:
                    pass
        
        return instance

class StaffInvitationSerializer(serializers.Serializer):
    email = serializers.EmailField()
    name = serializers.CharField(max_length=255)
    role = serializers.CharField(max_length=50)
    store_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    message = serializers.CharField(max_length=500, required=False)
    
    def validate_role(self, value):
        try:
            Role.objects.get(code=value, is_active=True)
            return value
        except Role.DoesNotExist:
            raise serializers.ValidationError("Invalid role")
    
    def validate_store_ids(self, value):
        user = self.context['request'].user
        tenant_stores = user.tenant.store_set.filter(is_active=True)
        
        for store_id in value:
            if not tenant_stores.filter(id=store_id).exists():
                raise serializers.ValidationError(f"Store {store_id} not found or not accessible")
        
        return value

class StaffInvitationResponseSerializer(serializers.Serializer):
    invitation_id = serializers.UUIDField()
    email = serializers.EmailField()
    status = serializers.CharField()
    message = serializers.CharField()
    expires_at = serializers.DateTimeField()

class UserProfileUpdateSerializer(serializers.ModelSerializer):
    store_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'role', 'is_active', 'store_ids']
    
    def validate_role(self, value):
        user = self.context['request'].user
        
        # Prevent users from changing their own role to admin
        if self.instance and self.instance.id == user.id and value.code == 'admin':
            raise serializers.ValidationError("Cannot change your own role to admin")
        
        return value 