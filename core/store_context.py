from django.core.cache import cache
from django.conf import settings
from .models import Store
from users.models import User

class StoreContext:
    """Manages current store context for users"""
    
    @staticmethod
    def get_cache_key(user_id):
        return f"store_context_{user_id}"
    
    @staticmethod
    def set_current_store(user_id, store_code):
        """Set current store for user"""
        try:
            # Get the user to access their tenant
            user = User.objects.get(id=user_id)
            if not user.tenant:
                return None
            
            # Look up store within the user's tenant context
            store = Store.objects.filter(
                store_code=store_code, 
                tenant=user.tenant,
                is_active=True
            ).first()
            
            if store:
                cache.set(
                    StoreContext.get_cache_key(user_id),
                    {
                        'store_id': str(store.id),
                        'store_code': store.store_code,
                        'store_name': store.name,
                        'tenant_id': str(store.tenant.id)
                    },
                    timeout=getattr(settings, 'STORE_CONTEXT_CACHE_TIMEOUT', 3600)
                )
                return store
            return None
        except User.DoesNotExist:
            return None
    
    @staticmethod
    def get_current_store(user_id):
        """Get current store for user"""
        cache_key = StoreContext.get_cache_key(user_id)
        store_data = cache.get(cache_key)
        
        if store_data:
            try:
                return Store.objects.get(id=store_data['store_id'], is_active=True)
            except Store.DoesNotExist:
                cache.delete(cache_key)
                return None
        return None
    
    @staticmethod
    def clear_current_store(user_id):
        """Clear current store for user"""
        cache.delete(StoreContext.get_cache_key(user_id))
    
    @staticmethod
    def get_store_by_code(store_code, tenant=None):
        """Get store by code within specific tenant context"""
        try:
            if tenant:
                return Store.objects.get(store_code=store_code, tenant=tenant, is_active=True)
            else:
                return Store.objects.get(store_code=store_code, is_active=True)
        except Store.DoesNotExist:
            return None 