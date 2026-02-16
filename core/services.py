import uuid
from django.db import transaction, connection
from django.core.management import call_command
from django.utils.text import slugify
from django.utils import timezone
from decimal import Decimal
from datetime import datetime, timedelta
from .models import Tenant, Store, TenantSubscription, SubscriptionPayment, SubscriptionPlan, CheckoutSession, Invoice
from users.models import User
import requests
import hmac
import hashlib
import json
import logging
import secrets
import string
from django.conf import settings
import os
from .microservice_client import create_payment_service, PaymentGatewayError

logger = logging.getLogger(__name__)


class WebhookKeyService:
    """Service for managing webhook secret keys"""
    
    @staticmethod
    def generate_webhook_key(length=64):
        """
        Generate a secure random webhook key
        
        Args:
            length (int): Length of the key (default: 64)
            
        Returns:
            str: Secure random webhook key
        """
        # Use secrets module for cryptographically secure random generation
        alphabet = string.ascii_letters + string.digits + '-_'
        return ''.join(secrets.choice(alphabet) for _ in range(length))
    
    @staticmethod
    def get_webhook_key():
        """
        Get the current webhook key from environment or generate a new one
        
        Returns:
            str: Current webhook key
        """
        # First try to get from environment
        webhook_key = os.environ.get('WEBHOOK_SECRET_KEY')
        
        if not webhook_key or webhook_key == 'your-webhook-secret-key':
            # Generate a new key if not set or using default
            webhook_key = WebhookKeyService.generate_webhook_key()
            
            # Store in environment (this will persist for the current session)
            os.environ['WEBHOOK_SECRET_KEY'] = webhook_key
            
            logger.info("Generated new webhook secret key")
        
        return webhook_key
    
    @staticmethod
    def regenerate_webhook_key():
        """
        Regenerate the webhook key and update environment
        
        Returns:
            str: New webhook key
        """
        new_key = WebhookKeyService.generate_webhook_key()
        os.environ['WEBHOOK_SECRET_KEY'] = new_key
        
        logger.info("Regenerated webhook secret key")
        return new_key
    
    @staticmethod
    def save_webhook_key_to_file(key, file_path=None):
        """
        Save webhook key to a file for persistence
        
        Args:
            key (str): Webhook key to save
            file_path (str): Path to save the key (optional)
            
        Returns:
            bool: True if saved successfully
        """
        if not file_path:
            # Default to .env file in project root
            file_path = os.path.join(settings.BASE_DIR, '.env')
        
        try:
            # Read existing .env file
            env_content = ""
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    env_content = f.read()
            
            # Check if WEBHOOK_SECRET_KEY already exists
            lines = env_content.split('\n')
            key_updated = False
            
            for i, line in enumerate(lines):
                if line.startswith('WEBHOOK_SECRET_KEY='):
                    lines[i] = f'WEBHOOK_SECRET_KEY={key}'
                    key_updated = True
                    break
            
            # Add new line if key doesn't exist
            if not key_updated:
                lines.append(f'WEBHOOK_SECRET_KEY={key}')
            
            # Write back to file
            with open(file_path, 'w') as f:
                f.write('\n'.join(lines))
            
            logger.info(f"Webhook key saved to {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save webhook key to file: {e}")
            return False
    
    @staticmethod
    def get_webhook_key_info():
        """
        Get information about the current webhook key
        
        Returns:
            dict: Information about the webhook key
        """
        key = WebhookKeyService.get_webhook_key()
        return {
            'key_exists': bool(key and key != 'your-webhook-secret-key'),
            'key_length': len(key) if key else 0,
            'is_default': key == 'your-webhook-secret-key' if key else True,
            'key_preview': f"{key[:8]}..." if key and len(key) > 8 else key
        }


class SignupService:
    @staticmethod
    def create_tenant_with_admin(oauth_user_data, signup_data):
        """
        Creates complete tenant setup:
        1. Tenant record (public schema)
        2. PostgreSQL schema with migrations
        3. Admin user (public schema)
        4. Default store (tenant schema)
        5. Initial data (tenant schema)
        6. Default trial subscription (public schema)
        """
       
        # Generate unique schema name
        base_name = slugify(signup_data['business_name'])[:20]
        schema_name = f"{base_name}_{str(uuid.uuid4())[:8]}"
       
        # Create tenant in public schema
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO public")
            tenant = Tenant.objects.create(
                name=signup_data['business_name'],
                schema_name=schema_name,
                is_active=True
            )
        
        try:
            # Create PostgreSQL schema
            with connection.cursor() as cursor:
                cursor.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema_name}"')
            
            # Run migrations in tenant schema (same pattern as migrate_tenant.py)
            with connection.cursor() as cursor:
                cursor.execute(f'SET search_path TO "{schema_name}"')
                
                # Run migrations in tenant schema
                call_command('migrate', verbosity=1, interactive=False)
                call_command('loaddata', 'fixtures/initial_data.json', verbosity=0)
                print("step1")
            
            # Create admin user in public schema
            with connection.cursor() as cursor:
                cursor.execute("SET search_path TO public")
                
                # Create admin user in public schema with tenant FK
                admin_user = User.objects.create(
                    central_id=oauth_user_data['id'],
                    tenant=tenant,  # Link to tenant
                    email=oauth_user_data.get('email', signup_data.get('email')),
                    username=f"{oauth_user_data.get('name', signup_data.get('owner_name'))}_{str(uuid.uuid4())[:8]}",
                    first_name=oauth_user_data.get('name', '').split()[0] if oauth_user_data.get('name') else '',
                    last_name=' '.join(oauth_user_data.get('name', '').split()[1:]) if oauth_user_data.get('name') and len(oauth_user_data.get('name', '').split()) > 1 else '',
                    role_id='admin',
                    is_active=True,
                    is_staff=True
                )
                print("step2")
            
            # Create tenant-specific data in tenant schema
            with connection.cursor() as cursor:
                cursor.execute(f'SET search_path TO "{schema_name}"')
                
                # Create default store in tenant schema
                default_store = Store.objects.create(
                    tenant=tenant,
                    name=signup_data.get('store_name'),
                    address=signup_data.get('address', ''),
                    phone=signup_data.get('phone', ''),
                    store_code=f"{str(signup_data.get('store_name')).upper()[:5]}_{str(uuid.uuid4())[:4]}",
                    is_active=True
                )
                print("step3")
                
                # Assign admin to default store (in tenant schema)
                from users.models import UserStore
                UserStore.objects.create(
                    user=admin_user,
                    store=default_store
                )
            
            # Create default trial subscription in public schema
            with connection.cursor() as cursor:
                cursor.execute("SET search_path TO public")
                subscription = SignupService.create_default_subscription(tenant)
                print("step4 - Created default subscription")
            
            return {
                'tenant': tenant,
                'user': admin_user,
                'store': default_store,
                'subscription': subscription,
                'success': True
            }
            
        except Exception as e:
            # Cleanup on failure
            print("error occured ",e)
            with connection.cursor() as cursor:
                cursor.execute(f'DROP SCHEMA IF EXISTS "{schema_name}" CASCADE')
            tenant.delete()
            raise e

    @staticmethod
    def create_default_subscription(tenant):
        """
        Creates a default trial subscription for new tenants.
        Returns the created subscription or gets existing default plan.
        """
        # Get or create default trial plan
        default_plan, created = SubscriptionPlan.objects.get_or_create(
            name="Trial Plan",
            defaults={
                'tier': 'tier1',
                'price_per_month': Decimal('0.00'),  # Free trial
                'included_users': 1,
                'included_stores': 1,
                'extra_user_price': Decimal('5.00'),
                'extra_store_price': Decimal('10.00'),
                'features': {
                    'trial_period': '24 hours',
                    'basic_features': True,
                    'reports': 'basic',
                    'support': 'email'
                },
                'description': 'Free trial plan for new users - 24 hours',
                'is_active': True
            }
        )
        
        if created:
            print(f"✅ Created default trial plan: {default_plan.name}")
        else:
            print(f"✅ Using existing trial plan: {default_plan.name}")
        
        # Create trial subscription
        trial_start = timezone.now()
        trial_end = trial_start + timedelta(hours=24)  # 24-hour trial
        
        subscription = TenantSubscription.objects.create(
            tenant=tenant,
            plan=default_plan,
            status='trial',  # Start with trial status
            current_period_start=trial_start,
            current_period_end=trial_end,
            users_limit=default_plan.included_users,
            stores_limit=default_plan.included_stores,
            extra_users=0,
            extra_stores=0,
            next_billing_date=trial_end,  # First billing after trial ends
            notes=f"Auto-created trial subscription for new tenant: {tenant.name}"
        )
        
        print(f"✅ Created trial subscription for {tenant.name} (expires: {trial_end.strftime('%Y-%m-%d %H:%M')})")
        return subscription

    @staticmethod
    def validate_signup_data(data):
        """Validate required signup fields"""
        required_fields = ['business_name', 'owner_name']
        errors = {}
        
        for field in required_fields:
            if not data.get(field):
                errors[field] = 'This field is required'
        
        # Validate business name uniqueness (in public schema)
        with connection.cursor() as cursor:
            cursor.execute("SET search_path TO public")
            if data.get('business_name'):
                if Tenant.objects.filter(name=data['business_name']).exists():
                    errors['business_name'] = 'A pharmacy with this name already exists'
        
        return errors

class TenantService:
    @staticmethod
    def get_tenant_info(user):
        """Get tenant information for authenticated user"""
        from .models import TenantSubscription
        
        # Get subscription information
        subscription_data = None
        try:
            subscription = TenantSubscription.objects.get(tenant=user.tenant)
            from .serializers import TenantSubscriptionSerializer
            subscription_serializer = TenantSubscriptionSerializer(subscription)
            subscription_data = subscription_serializer.data
        except TenantSubscription.DoesNotExist:
            subscription_data = None
        
        return {
            'tenant_id': str(user.tenant.id),
            'tenant_name': user.tenant.name,
            'schema_name': user.tenant.schema_name,
            'user_stores': [
                {
                    'id': str(store.id),
                    'name': store.name,
                    'address': store.address,
                    'phone': store.phone
                } for store in user.stores.filter(is_active=True)
            ],
            'subscription': subscription_data
        }

class BillingService:
    """Service for handling subscription billing calculations and invoice generation"""
    
    @staticmethod
    def calculate_subscription_bill(tenant_subscription, billing_date=None):
        """
        Calculate the bill for a tenant subscription
        
        Args:
            tenant_subscription: TenantSubscription instance
            billing_date: Optional billing date (defaults to current date)
        
        Returns:
            dict: Billing calculation with breakdown
        """
        if not billing_date:
            billing_date = timezone.now().date()
        
        plan = tenant_subscription.plan
        tenant = tenant_subscription.tenant
        
        # Get current usage
        current_users = User.objects.filter(tenant=tenant, is_active=True).count()
        current_stores = Store.objects.filter(tenant=tenant, is_active=True).count()
        
        # Calculate base plan cost
        base_plan_cost = plan.price_per_month or Decimal('0.00')
        
        # Calculate extra users cost
        included_users = plan.included_users
        extra_users = max(0, current_users - included_users)
        extra_users_cost = extra_users * (plan.extra_user_price or Decimal('0.00'))
        
        # Calculate extra stores cost
        included_stores = plan.included_stores
        extra_stores = max(0, current_stores - included_stores)
        extra_stores_cost = extra_stores * (plan.extra_store_price or Decimal('0.00'))
        
        # Calculate total
        subtotal = base_plan_cost + extra_users_cost + extra_stores_cost
        
        # Apply any discounts (placeholder for future discount system)
        discount_amount = Decimal('0.00')
        
        # Calculate tax (placeholder for future tax system)
        tax_rate = Decimal('0.00')  # 0% tax for now
        tax_amount = subtotal * tax_rate
        
        # Final total
        total = subtotal - discount_amount + tax_amount
        
        return {
            'billing_date': billing_date,
            'billing_period': {
                'start': tenant_subscription.current_period_start,
                'end': tenant_subscription.current_period_end
            },
            'plan_details': {
                'plan_name': plan.name,
                'plan_tier': plan.tier,
                'base_price': base_plan_cost
            },
            'usage_summary': {
                'current_users': current_users,
                'included_users': included_users,
                'extra_users': extra_users,
                'current_stores': current_stores,
                'included_stores': included_stores,
                'extra_stores': extra_stores
            },
            'cost_breakdown': {
                'base_plan': base_plan_cost,
                'extra_users': {
                    'quantity': extra_users,
                    'unit_price': plan.extra_user_price or Decimal('0.00'),
                    'total': extra_users_cost
                },
                'extra_stores': {
                    'quantity': extra_stores,
                    'unit_price': plan.extra_store_price or Decimal('0.00'),
                    'total': extra_stores_cost
                },
                'subtotal': subtotal,
                'discount': discount_amount,
                'tax': {
                    'rate': tax_rate,
                    'amount': tax_amount
                },
                'total': total
            },
            'currency': 'USD',
            'status': 'calculated'
        }
    
    @staticmethod
    def generate_invoice(tenant_subscription, billing_date=None):
        """
        Generate a complete invoice for a tenant subscription
        
        Args:
            tenant_subscription: TenantSubscription instance
            billing_date: Optional billing date
        
        Returns:
            dict: Complete invoice with line items
        """
        billing_calculation = BillingService.calculate_subscription_bill(tenant_subscription, billing_date)
        
        # Generate invoice number
        invoice_number = f"INV-{str(tenant_subscription.tenant.id)[:8]}-{billing_calculation['billing_date'].strftime('%Y%m%d')}"
        
        # Create line items
        line_items = []
        
        # Base plan line item
        if billing_calculation['cost_breakdown']['base_plan'] > 0:
            line_items.append({
                'description': f"{billing_calculation['plan_details']['plan_name']} - Base Plan",
                'quantity': 1,
                'unit_price': str(billing_calculation['cost_breakdown']['base_plan']),
                'total': str(billing_calculation['cost_breakdown']['base_plan']),
                'type': 'base_plan'
            })
        
        # Extra users line item
        extra_users = billing_calculation['cost_breakdown']['extra_users']
        if extra_users['quantity'] > 0:
            line_items.append({
                'description': f"Extra Users ({extra_users['quantity']} users)",
                'quantity': extra_users['quantity'],
                'unit_price': str(extra_users['unit_price']),
                'total': str(extra_users['total']),
                'type': 'extra_users'
            })
        
        # Extra stores line item
        extra_stores = billing_calculation['cost_breakdown']['extra_stores']
        if extra_stores['quantity'] > 0:
            line_items.append({
                'description': f"Extra Stores ({extra_stores['quantity']} stores)",
                'quantity': extra_stores['quantity'],
                'unit_price': str(extra_stores['unit_price']),
                'total': str(extra_stores['total']),
                'type': 'extra_stores'
            })
        
        # Discount line item (if any)
        if billing_calculation['cost_breakdown']['discount'] > 0:
            line_items.append({
                'description': 'Discount',
                'quantity': 1,
                'unit_price': str(-billing_calculation['cost_breakdown']['discount']),
                'total': str(-billing_calculation['cost_breakdown']['discount']),
                'type': 'discount'
            })
        
        # Tax line item (if any)
        if billing_calculation['cost_breakdown']['tax']['amount'] > 0:
            line_items.append({
                'description': f"Tax ({billing_calculation['cost_breakdown']['tax']['rate'] * 100}%)",
                'quantity': 1,
                'unit_price': str(billing_calculation['cost_breakdown']['tax']['amount']),
                'total': str(billing_calculation['cost_breakdown']['tax']['amount']),
                'type': 'tax'
            })
        
        return {
            'invoice_number': invoice_number,
            'tenant': {
                'id': str(tenant_subscription.tenant.id),
                'name': tenant_subscription.tenant.name
            },
            'subscription': {
                'id': str(tenant_subscription.id),
                'status': tenant_subscription.status
            },
            'billing_date': billing_calculation['billing_date'],
            'due_date': billing_calculation['billing_date'] + timedelta(days=30),  # 30 days payment terms
            'billing_period': billing_calculation['billing_period'],
            'line_items': line_items,
            'summary': {
                'subtotal': str(billing_calculation['cost_breakdown']['subtotal']),
                'discount': str(billing_calculation['cost_breakdown']['discount']),
                'tax': str(billing_calculation['cost_breakdown']['tax']['amount']),
                'total': str(billing_calculation['cost_breakdown']['total'])
            },
            'currency': billing_calculation['currency'],
            'status': 'draft'
        }
    
    @staticmethod
    @transaction.atomic
    def create_payment_record(tenant_subscription, invoice_data, payment_data):
        """
        Create a payment record for a subscription
        
        Args:
            tenant_subscription: TenantSubscription instance
            invoice_data: Invoice data from generate_invoice
            payment_data: Payment information
        
        Returns:
            SubscriptionPayment: Created payment record
        """
        payment = SubscriptionPayment.objects.create(
            tenant=tenant_subscription.tenant,
            subscription=tenant_subscription,
            amount=invoice_data['summary']['total'],
            currency=invoice_data['currency'],
            status=payment_data.get('status', 'completed'),
            payment_method=payment_data.get('payment_method', 'manual'),
            external_reference=payment_data.get('external_reference', ''),
            paid_at=payment_data.get('paid_at', timezone.now()),
            notes=payment_data.get('notes', f"Invoice: {invoice_data['invoice_number']}")
        )
        
        # Update subscription with payment info
        tenant_subscription.last_payment_amount = payment.amount
        tenant_subscription.last_payment_date = payment.paid_at
        tenant_subscription.save()
        
        return payment
    
    @staticmethod
    def get_billing_history(tenant_subscription, limit=12):
        """
        Get billing history for a subscription
        
        Args:
            tenant_subscription: TenantSubscription instance
            limit: Number of records to return
        
        Returns:
            list: List of billing records
        """
        payments = SubscriptionPayment.objects.filter(
            subscription=tenant_subscription
        ).order_by('-created_at')[:limit]
        
        history = []
        for payment in payments:
            history.append({
                'payment_id': str(payment.id),
                'amount': payment.amount,
                'currency': payment.currency,
                'status': payment.status,
                'payment_method': payment.payment_method,
                'paid_at': payment.paid_at,
                'created_at': payment.created_at,
                'notes': payment.notes
            })
        
        return history
    
    @staticmethod
    def get_upcoming_bills(tenant_subscription):
        """
        Get upcoming billing information
        
        Args:
            tenant_subscription: TenantSubscription instance
        
        Returns:
            dict: Upcoming billing information
        """
        next_billing_date = tenant_subscription.next_billing_date
        if not next_billing_date:
            # Calculate next billing date based on current period
            next_billing_date = tenant_subscription.current_period_end
        
        # Calculate next few billing periods
        upcoming_bills = []
        current_date = next_billing_date
        
        for i in range(3):  # Next 3 billing periods
            bill_date = current_date + timedelta(days=30 * i)
            bill_calculation = BillingService.calculate_subscription_bill(
                tenant_subscription, 
                bill_date.date()
            )
            
            upcoming_bills.append({
                'billing_date': bill_date,
                'amount': bill_calculation['cost_breakdown']['total'],
                'currency': bill_calculation['currency'],
                'period': {
                    'start': bill_calculation['billing_period']['start'],
                    'end': bill_calculation['billing_period']['end']
                }
            })
        
        return {
            'next_billing_date': next_billing_date,
            'upcoming_bills': upcoming_bills,
            'current_balance': Decimal('0.00'),  # Placeholder for balance tracking
            'payment_terms': 'Net 30'  # 30 days payment terms
        }

    @staticmethod
    def calculate_plan_pricing(current_subscription, new_plan, billing_cycle='monthly', coupon_code=None):
        """
        Calculate pricing for plan upgrade or change
        
        Args:
            current_subscription: Current TenantSubscription instance
            new_plan: New SubscriptionPlan instance
            billing_cycle: 'monthly' or 'annual'
            coupon_code: Optional coupon code for discount
        
        Returns:
            dict: Pricing breakdown with total amount
        """
        # Base plan cost
        base_cost = new_plan.price_per_month or Decimal('0.00')
        
        # Apply billing cycle multiplier
        if billing_cycle == 'annual':
            # 20% discount for annual billing
            base_cost = base_cost * Decimal('0.8') * 12
        else:
            base_cost = base_cost
        
        # Calculate extra usage costs
        current_users = User.objects.filter(tenant=current_subscription.tenant, is_active=True).count()
        current_stores = Store.objects.filter(tenant=current_subscription.tenant, is_active=True).count()
        
        extra_users = max(0, current_users - new_plan.included_users)
        extra_stores = max(0, current_stores - new_plan.included_stores)
        
        extra_users_cost = extra_users * (new_plan.extra_user_price or Decimal('0.00'))
        extra_stores_cost = extra_stores * (new_plan.extra_store_price or Decimal('0.00'))
        
        # Calculate subtotal
        subtotal = base_cost + extra_users_cost + extra_stores_cost
        
        # Apply coupon discount
        discount_amount = Decimal('0.00')
        if coupon_code:
            # Mock coupon logic - replace with actual coupon system
            if coupon_code.upper() == 'WELCOME10':
                discount_amount = subtotal * Decimal('0.10')  # 10% discount
            elif coupon_code.upper() == 'ANNUAL20':
                if billing_cycle == 'annual':
                    discount_amount = subtotal * Decimal('0.20')  # 20% discount
        
        # Calculate total
        total_amount = subtotal - discount_amount
        
        return {
            'base_plan_cost': str(base_cost),
            'extra_users_cost': str(extra_users_cost),
            'extra_stores_cost': str(extra_stores_cost),
            'subtotal': str(subtotal),
            'discount_amount': str(discount_amount),
            'total_amount': str(total_amount),
            'currency': 'USD',
            'billing_cycle': billing_cycle,
            'coupon_code': coupon_code,
            'usage_breakdown': {
                'current_users': current_users,
                'current_stores': current_stores,
                'included_users': new_plan.included_users,
                'included_stores': new_plan.included_stores,
                'extra_users': extra_users,
                'extra_stores': extra_stores
            }
        }


class SubscriptionPaymentService:
    """Service for handling subscription payment operations"""
    
    def __init__(self):
        self.base_url = settings.SUBSCRIPTION_PAYMENT_SERVICE_URL
        self.timeout = settings.SUBSCRIPTION_PAYMENT_SERVICE_TIMEOUT
        self.api_key = settings.PAYMENT_SERVICE_API_KEY
        self.api_secret = settings.PAYMENT_SERVICE_API_SECRET
    
    def _get_access_token(self):
        """Get access token from payment service"""
        try:
            import urllib.parse
            
            # Get client credentials and handle special characters
            client_id = os.environ.get('CLIENT_ID')
            client_secret = os.environ.get('CLIENT_SECRET')
            
            # Remove quotes if present
            if client_secret and client_secret.startswith('"') and client_secret.endswith('"'):
                client_secret = client_secret[1:-1]
            
            # Try OAuth2 client credentials flow with form data
            token_data = {
                'grant_type': 'client_credentials',
                'client_id': client_id,
                'client_secret': client_secret
            }
            
            # Try JSON first
            response = requests.post(
                f"{self.base_url}/oauth/token",
                json=token_data,
                headers={'Content-Type': 'application/json'},
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get('access_token')
            else:
                # Try form-encoded data
                response = requests.post(
                    f"{self.base_url}/oauth/token",
                    data=token_data,
                    headers={'Content-Type': 'application/x-www-form-urlencoded'},
                    timeout=self.timeout
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get('access_token')
                else:
                    logger.warning(f"OAuth token request failed: {response.status_code}")
                    return None
                
        except Exception as e:
            logger.warning(f"Failed to get access token: {e}")
            return None
    
    def _get_headers(self):
        """Get headers for API requests"""
        # Try to get access token first
        access_token = self._get_access_token()
        
        if access_token:
            return {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {access_token}'
            }
        else:
            # Fallback to API key authentication
            return {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.api_key}',
                'X-API-Key': self.api_key,
                'X-API-Secret': self.api_secret
            }
    
    def test_token_retrieval(self):
        """Test token retrieval from payment service"""
        results = []
        
        # Method 1: OAuth2 client credentials
        try:
            # Get client credentials and handle special characters
            client_id = os.environ.get('CLIENT_ID')
            client_secret = os.environ.get('CLIENT_SECRET')
            
            # Remove quotes if present
            if client_secret and client_secret.startswith('"') and client_secret.endswith('"'):
                client_secret = client_secret[1:-1]
            
            token_data = {
                'grant_type': 'client_credentials',
                'client_id': client_id,
                'client_secret': client_secret
            }
            
            response = requests.post(
                f"{self.base_url}/oauth/token",
                json=token_data,
                headers={'Content-Type': 'application/json'},
                timeout=self.timeout
            )
            
            results.append({
                'method': 'OAuth2 client_credentials (JSON)',
                'status_code': response.status_code,
                'response': response.text[:100] + '...' if len(response.text) > 100 else response.text
            })
        except Exception as e:
            results.append({
                'method': 'OAuth2 client_credentials (JSON)',
                'error': str(e)
            })
        
        # Method 2: Basic auth with client credentials
        try:
            import base64
            # Get client credentials and handle special characters
            client_id = os.environ.get('CLIENT_ID')
            client_secret = os.environ.get('CLIENT_SECRET')
            
            # Remove quotes if present
            if client_secret and client_secret.startswith('"') and client_secret.endswith('"'):
                client_secret = client_secret[1:-1]
            
            credentials = f"{client_id}:{client_secret}"
            encoded_credentials = base64.b64encode(credentials.encode()).decode()
            
            response = requests.post(
                f"{self.base_url}/oauth/token",
                data={'grant_type': 'client_credentials'},
                headers={
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'Authorization': f'Basic {encoded_credentials}'
                },
                timeout=self.timeout
            )
            
            results.append({
                'method': 'Basic auth client_credentials',
                'status_code': response.status_code,
                'response': response.text[:100] + '...' if len(response.text) > 100 else response.text
            })
        except Exception as e:
            results.append({
                'method': 'Basic auth client_credentials',
                'error': str(e)
            })
        
        # Method 3: Direct API key authentication
        try:
            # Get client credentials and handle special characters
            client_id = os.environ.get('CLIENT_ID')
            client_secret = os.environ.get('CLIENT_SECRET')
            
            # Remove quotes if present
            if client_secret and client_secret.startswith('"') and client_secret.endswith('"'):
                client_secret = client_secret[1:-1]
            
            response = requests.get(
                f"{self.base_url}/health",
                headers={
                    'X-API-Key': client_id,
                    'X-API-Secret': client_secret
                },
                timeout=self.timeout
            )
            
            results.append({
                'method': 'API Key/Secret headers',
                'status_code': response.status_code,
                'response': response.text[:100] + '...' if len(response.text) > 100 else response.text
            })
        except Exception as e:
            results.append({
                'method': 'API Key/Secret headers',
                'error': str(e)
            })
        
        # Method 4: Check for other authentication endpoints
        auth_endpoints = [
            '/api/auth/token',
            '/api/auth/login',
            '/api/auth/access-token',
            '/auth/token',
            '/auth/login',
            '/token',
            '/login'
        ]
        
        for endpoint in auth_endpoints:
            try:
                # Get client credentials and handle special characters
                client_id = os.environ.get('CLIENT_ID')
                client_secret = os.environ.get('CLIENT_SECRET')
                
                # Remove quotes if present
                if client_secret and client_secret.startswith('"') and client_secret.endswith('"'):
                    client_secret = client_secret[1:-1]
                
                response = requests.post(
                    f"{self.base_url}{endpoint}",
                    json={
                        'client_id': client_id,
                        'client_secret': client_secret
                    },
                    headers={'Content-Type': 'application/json'},
                    timeout=self.timeout
                )
                
                results.append({
                    'method': f'POST {endpoint}',
                    'status_code': response.status_code,
                    'response': response.text[:100] + '...' if len(response.text) > 100 else response.text
                })
            except Exception as e:
                results.append({
                    'method': f'POST {endpoint}',
                    'error': str(e)
                })
        
        # Check if any method worked
        successful_methods = [r for r in results if r.get('status_code') == 200]
        
        # Add debug information
        debug_info = {
            'client_id': client_id,
            'client_secret_length': len(client_secret) if client_secret else 0,
            'client_secret_preview': client_secret[:10] + '...' + client_secret[-10:] if client_secret and len(client_secret) > 20 else client_secret
        }
        
        if successful_methods:
            return {
                'status': 'success',
                'message': f'Found {len(successful_methods)} working authentication method(s)',
                'methods': results,
                'debug': debug_info
            }
        else:
            return {
                'status': 'failed',
                'message': 'No authentication method worked',
                'methods': results,
                'debug': debug_info
            }
    
    def _make_request(self, method, endpoint, data=None, params=None):
        """Make HTTP request to payment service"""
        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()
        
        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=self.timeout)
            elif method.upper() == 'POST':
                response = requests.post(url, headers=headers, json=data, timeout=self.timeout)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Payment service request failed: {e}")
            raise PaymentServiceError(f"Payment service communication failed: {str(e)}")
    
    @transaction.atomic
    def process_subscription_payment(self, subscription_id, amount, payment_method='wallet', 
                                   phone_number=None, description=None, user=None):
        """
        Process subscription payment using microservice payment gateway
        
        Args:
            subscription_id: Subscription ID
            amount: Payment amount
            payment_method: Payment method (wallet, mpesa, card)
            phone_number: Phone number for M-Pesa payments
            description: Payment description
            user: User making the payment
            
        Returns:
            dict: Payment result
        """
        try:
            # Validate subscription
            subscription = TenantSubscription.objects.get(id=subscription_id)
            
            # Validate payment method
            valid_methods = ['wallet', 'mpesa', 'card']
            if payment_method not in valid_methods:
                raise ValueError(f"Invalid payment method: {payment_method}. Must be one of: {valid_methods}")
            
            # Validate phone number for M-Pesa
            if payment_method == 'mpesa' and not phone_number:
                raise ValueError("Phone number is required for M-Pesa payments")
            
            # Create payment record
            payment = SubscriptionPayment.objects.create(
                tenant=subscription.tenant,
                subscription=subscription,
                amount=amount,
                currency='KES',
                status='pending',
                payment_method=payment_method,
                notes=description or f"Subscription payment via {payment_method}"
            )
            
            # Get customer information
            customer_phone = phone_number or getattr(subscription.tenant, 'phone', None)
            customer_email = getattr(subscription.tenant, 'email', None) or getattr(user, 'email', None) if user else None
            customer_id = f"tenant_{subscription.tenant.id}"
            
            # Use microservice payment client
            payment_service = create_payment_service()
            
            # Process payment based on method
            if payment_method == 'wallet':
                if not customer_phone or not customer_email:
                    raise ValueError("Phone number and email are required for wallet payments")
                
                result = payment_service.process_wallet_payment(
                    order_id=f"sub_{subscription_id}_{payment.id}",
                    amount=float(amount),
                    customer_phone=customer_phone,
                    customer_email=customer_email,
                    customer_id=customer_id,
                    description=description or f"Subscription payment for {subscription.plan.name}"
                )
                
            elif payment_method == 'mpesa':
                if not customer_phone:
                    raise ValueError("Phone number is required for M-Pesa payments")
                
                result = payment_service.process_mpesa_payment(
                    order_id=f"sub_{subscription_id}_{payment.id}",
                    amount=float(amount),
                    customer_phone=customer_phone,
                    customer_id=customer_id,
                    description=description or f"M-Pesa payment for {subscription.plan.name}"
                )
                
            elif payment_method == 'card':
                if not customer_email:
                    raise ValueError("Email is required for card payments")
                
                result = payment_service.process_card_payment(
                    order_id=f"sub_{subscription_id}_{payment.id}",
                    amount=float(amount),
                    customer_email=customer_email,
                    customer_id=customer_id,
                    description=description or f"Card payment for {subscription.plan.name}"
                )
            
            # Handle payment response
            processed_result = payment_service.handle_payment_response(result)
            
            # Update payment record based on response
            if processed_result['status'] == 'completed':
                # Payment completed immediately (wallet payments)
                payment.external_reference = processed_result.get('external_reference')
                payment.status = 'completed'
                payment.paid_at = timezone.now()
                payment.save()
                
                # Update subscription
                subscription.last_payment_amount = amount
                subscription.last_payment_date = timezone.now()
                subscription.save()
                
                return {
                    'status': 'success',
                    'message': 'Payment completed successfully',
                    'data': {
                        'transaction_id': processed_result.get('transaction_id'),
                        'external_reference': processed_result.get('external_reference'),
                        'payment_status': 'completed'
                    }
                }
                
            elif processed_result['status'] == 'processing':
                # Payment is being processed (M-Pesa payments)
                payment.external_reference = processed_result.get('external_reference')
                payment.status = 'processing'
                payment.save()
                
                return {
                    'status': 'processing',
                    'message': 'Payment is being processed',
                    'data': {
                        'transaction_id': processed_result.get('transaction_id'),
                        'external_reference': processed_result.get('external_reference'),
                        'payment_status': 'processing',
                        'action_required': 'wait_for_webhook'
                    }
                }
                
            else:
                # Payment failed
                payment.status = 'failed'
                payment.notes = processed_result.get('message', 'Payment failed')
                payment.save()
                
                return {
                    'status': 'error',
                    'message': processed_result.get('message', 'Payment failed'),
                    'data': {
                        'error_code': processed_result.get('error_code'),
                        'payment_status': 'failed'
                    }
                }
                
        except TenantSubscription.DoesNotExist:
            raise ValueError(f"Subscription {subscription_id} not found")
        except PaymentGatewayError as e:
            logger.error(f"Payment gateway error: {e}")
            raise PaymentServiceError(f"Payment gateway error: {str(e)}")
        except Exception as e:
            logger.error(f"Payment processing failed: {e}")
            raise PaymentServiceError(f"Payment processing failed: {str(e)}")
    
    def get_payment_history(self, user, page=1, page_size=20, status=None, 
                           payment_method=None, start_date=None, end_date=None):
        """
        Get subscription payment history
        
        Args:
            user: User requesting history
            page: Page number
            page_size: Items per page
            status: Filter by status
            payment_method: Filter by payment method
            start_date: Filter from date
            end_date: Filter to date
            
        Returns:
            dict: Payment history with pagination
        """
        try:
            # Get user's tenant
            tenant = getattr(user, 'tenant', None)
            if not tenant:
                raise ValueError("User has no associated tenant")
            
            # Build query parameters
            params = {
                'page': page,
                'page_size': min(page_size, 100),  # Max 100 per page
                'tenant_id': str(tenant.id)
            }
            
            if status:
                params['status'] = status
            if payment_method:
                params['payment_method'] = payment_method
            if start_date:
                params['start_date'] = start_date
            if end_date:
                params['end_date'] = end_date
            
            # Get payment history from external service
            result = self._make_request('GET', '/api/accounts/subscriptions/history/', params=params)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to get payment history: {e}")
            raise PaymentServiceError(f"Failed to get payment history: {str(e)}")
    
    def calculate_fees(self, amount, payment_method='wallet'):
        """
        Calculate subscription fees
        
        Args:
            amount: Base amount
            payment_method: Payment method
            
        Returns:
            dict: Fee calculation result
        """
        try:
            params = {
                'amount': str(amount),
                'payment_method': payment_method
            }
            
            result = self._make_request('GET', '/api/accounts/subscriptions/fees/', params=params)
            return result
            
        except Exception as e:
            logger.error(f"Failed to calculate fees: {e}")
            raise PaymentServiceError(f"Failed to calculate fees: {str(e)}")
    
    def configure_webhook(self, webhook_url, webhook_secret=None, webhook_enabled=True):
        """
        Configure webhook settings with external payment service
        
        Args:
            webhook_url: URL where external service should send webhooks
            webhook_secret: Secret key for webhook signature verification
            webhook_enabled: Whether webhooks are enabled
            
        Returns:
            dict: Configuration result
        """
        try:
            webhook_data = {
                'webhook_url': webhook_url,
                'webhook_enabled': webhook_enabled
            }
            
            if webhook_secret:
                webhook_data['webhook_secret'] = webhook_secret
            
            result = self._make_request('POST', '/api/platform-webhooks/configure/', webhook_data)
            return result
            
        except Exception as e:
            logger.error(f"Failed to configure webhook: {e}")
            raise PaymentServiceError(f"Failed to configure webhook: {str(e)}")
    
    def get_webhook_settings(self):
        """
        Get current webhook settings from external payment service
        
        Returns:
            dict: Current webhook settings
        """
        try:
            result = self._make_request('GET', '/api/platform-webhooks/settings/')
            return result
            
        except Exception as e:
            logger.error(f"Failed to get webhook settings: {e}")
            raise PaymentServiceError(f"Failed to get webhook settings: {str(e)}")
    
    def test_webhook(self):
        """
        Test webhook configuration with external payment service
        
        Returns:
            dict: Test result
        """
        try:
            result = self._make_request('POST', '/api/platform-webhooks/test/')
            return result
            
        except Exception as e:
            logger.error(f"Failed to test webhook: {e}")
            raise PaymentServiceError(f"Failed to test webhook: {str(e)}")
    
    def get_webhook_status(self):
        """
        Get webhook status from external payment service
        
        Returns:
            dict: Webhook status information
        """
        try:
            result = self._make_request('GET', '/api/platform-webhooks/status/')
            return result
            
        except Exception as e:
            logger.error(f"Failed to get webhook status: {e}")
            raise PaymentServiceError(f"Failed to get webhook status: {str(e)}")

    def process_subscription_payment(self, checkout_session, payment_method, payment_details=None):
        """
        Process subscription payment through external payment gateway (checkout session flow)
        
        Args:
            checkout_session: CheckoutSession instance
            payment_method: Payment method ('wallet', 'mpesa', 'card')
            payment_details: Payment method specific details
            
        Returns:
            dict: Payment processing result
        """
        try:
            # Get payment gateway credentials from environment
            client_id = os.environ.get('CLIENT_ID')
            client_secret = os.environ.get('CLIENT_SECRET')
            gateway_url = os.environ.get('PAYMENT_GATEWAY_URL')
            
            if not all([client_id, client_secret, gateway_url]):
                raise PaymentServiceError("Payment gateway credentials not configured")
            
            # Get OAuth access token
            token_response = requests.post(f"{gateway_url}/o/token/", {
                'grant_type': 'client_credentials',
                'client_id': client_id,
                'client_secret': client_secret,
                'scope': 'read_payments write_payments'
            })
            
            if token_response.status_code != 200:
                raise PaymentServiceError(f"Failed to get access token: {token_response.text}")
            
            access_token = token_response.json()['access_token']
            
            # Process payment through external gateway
            payment_data = {
                'checkout_session_id': checkout_session.checkout_session_id,
                'subscription_id': str(checkout_session.subscription.id),
                'action_type': checkout_session.action_type,
                'amount': float(checkout_session.amount),
                'currency': checkout_session.currency,
                'payment_method': payment_method,
                'payment_details': payment_details or {},
                'metadata': checkout_session.metadata
            }
            
            # Add plan_id for upgrades
            if checkout_session.action_type == 'upgrade' and checkout_session.plan:
                payment_data['plan_id'] = str(checkout_session.plan.id)
            
            payment_response = requests.post(
                f"{gateway_url}/api/v1/checkout-sessions/{checkout_session.checkout_session_id}/process/",
                headers={'Authorization': f'Bearer {access_token}'},
                json=payment_data
            )
            
            if payment_response.status_code == 200:
                result = payment_response.json()
                return {
                    'status': 'success',
                    'external_reference': result.get('external_reference'),
                    'message': result.get('message', 'Payment processed successfully')
                }
            else:
                error_data = payment_response.json()
                return {
                    'status': 'failed',
                    'message': error_data.get('message', 'Payment failed'),
                    'error_code': error_data.get('error_code')
                }
                
        except Exception as e:
            logger.error(f"Payment service error: {e}")
            return {
                'status': 'failed',
                'message': str(e),
                'error_code': 'payment_service_error'
            }

    def create_checkout_session(self, gateway_data):
        """
        Create checkout session via external payment gateway
        
        Args:
            gateway_data: Data for creating checkout session
            
        Returns:
            dict: Gateway response
        """
        try:
            # Get payment gateway credentials from environment
            client_id = os.environ.get('CLIENT_ID')
            client_secret = os.environ.get('CLIENT_SECRET')
            gateway_url = os.environ.get('PAYMENT_GATEWAY_URL')
            
            if not all([client_id, client_secret, gateway_url]):
                raise PaymentServiceError("Payment gateway credentials not configured")
            
            # Get OAuth access token
            token_response = requests.post(f"{gateway_url}/o/token/", {
                'grant_type': 'client_credentials',
                'client_id': client_id,
                'client_secret': client_secret,
                'scope': 'read_payments write_payments'
            })
            
            if token_response.status_code != 200:
                raise PaymentServiceError(f"Failed to get access token: {token_response.text}")
            
            access_token = token_response.json()['access_token']
            
            # Create checkout session via external gateway
            response = requests.post(
                f"{gateway_url}/api/v1/checkout-sessions/create/",
                headers={'Authorization': f'Bearer {access_token}'},
                json=gateway_data
            )
            
            if response.status_code == 201:
                return {
                    'status': 'success',
                    'checkout_session': response.json()
                }
            else:
                error_data = response.json()
                return {
                    'status': 'failed',
                    'message': error_data.get('message', 'Failed to create checkout session'),
                    'error_code': error_data.get('error_code')
                }
                
        except Exception as e:
            logger.error(f"Failed to create checkout session via gateway: {e}")
            return {
                'status': 'failed',
                'message': str(e),
                'error_code': 'gateway_error'
            }

    def get_checkout_session_status(self, checkout_session_id):
        """
        Get checkout session status from external payment gateway
        
        Args:
            checkout_session_id: Checkout session ID
            
        Returns:
            dict: Status information
        """
        try:
            # Get payment gateway credentials from environment
            client_id = os.environ.get('CLIENT_ID')
            client_secret = os.environ.get('CLIENT_SECRET')
            gateway_url = os.environ.get('PAYMENT_GATEWAY_URL')
            
            if not all([client_id, client_secret, gateway_url]):
                raise PaymentServiceError("Payment gateway credentials not configured")
            
            # Get OAuth access token
            token_response = requests.post(f"{gateway_url}/o/token/", {
                'grant_type': 'client_credentials',
                'client_id': client_id,
                'client_secret': client_secret,
                'scope': 'read_payments write_payments'
            })
            
            if token_response.status_code != 200:
                raise PaymentServiceError(f"Failed to get access token: {token_response.text}")
            
            access_token = token_response.json()['access_token']
            
            # Get checkout session status from external gateway
            response = requests.get(
                f"{gateway_url}/api/v1/checkout-sessions/{checkout_session_id}/",
                headers={'Authorization': f'Bearer {access_token}'}
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    'status': 'error',
                    'message': 'Failed to get checkout session status'
                }
                
        except Exception as e:
            logger.error(f"Failed to get checkout session status: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    def cancel_checkout_session(self, checkout_session_id):
        """
        Cancel checkout session via external payment gateway
        
        Args:
            checkout_session_id: Checkout session ID
            
        Returns:
            dict: Cancellation result
        """
        try:
            # Get payment gateway credentials from environment
            client_id = os.environ.get('CLIENT_ID')
            client_secret = os.environ.get('CLIENT_SECRET')
            gateway_url = os.environ.get('PAYMENT_GATEWAY_URL')
            
            if not all([client_id, client_secret, gateway_url]):
                raise PaymentServiceError("Payment gateway credentials not configured")
            
            # Get OAuth access token
            token_response = requests.post(f"{gateway_url}/o/token/", {
                'grant_type': 'client_credentials',
                'client_id': client_id,
                'client_secret': client_secret,
                'scope': 'read_payments write_payments'
            })
            
            if token_response.status_code != 200:
                raise PaymentServiceError(f"Failed to get access token: {token_response.text}")
            
            access_token = token_response.json()['access_token']
            
            # Cancel checkout session via external gateway
            response = requests.post(
                f"{gateway_url}/api/v1/checkout-sessions/{checkout_session_id}/cancel/",
                headers={'Authorization': f'Bearer {access_token}'}
            )
            
            if response.status_code == 200:
                return {
                    'status': 'success',
                    'message': 'Checkout session canceled successfully'
                }
            else:
                error_data = response.json()
                return {
                    'status': 'failed',
                    'message': error_data.get('message', 'Failed to cancel checkout session'),
                    'error_code': error_data.get('error_code')
                }
                
        except Exception as e:
            logger.error(f"Failed to cancel checkout session: {e}")
            return {
                'status': 'failed',
                'message': str(e),
                'error_code': 'gateway_error'
            }


class WebhookService:
    """Service for handling webhook notifications from external payment services"""
    
    @staticmethod
    def verify_webhook_signature(payload, signature, secret_key):
        """Verify webhook signature for security"""
        import hmac
        import hashlib
        
        # Create expected signature
        expected_signature = hmac.new(
            secret_key.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(expected_signature, signature)
    
    @staticmethod
    def process_payment_webhook(payload):
        """Process incoming payment webhook notification from external service"""
        try:
            notification_type = payload.get('notification_type')
            payment_intent_id = payload.get('payment_intent_id')
            
            # Find checkout session by payment intent
            try:
                checkout_session = CheckoutSession.objects.get(
                    payment_intent_id=payment_intent_id
                )
            except CheckoutSession.DoesNotExist:
                logger.error(f"Checkout session not found for payment_intent_id: {payment_intent_id}")
                return {'status': 'error', 'message': 'Checkout session not found'}
            
            if notification_type == 'subscription_payment_completed':
                return WebhookService._process_subscription_payment_completed(payload, checkout_session)
            elif notification_type == 'subscription_payment_failed':
                return WebhookService._process_subscription_payment_failed(payload, checkout_session)
            else:
                logger.warning(f"Unknown webhook notification type: {notification_type}")
                return {'status': 'ignored', 'message': f'Unknown notification type: {notification_type}'}
                
        except Exception as e:
            logger.error(f"Failed to process payment webhook: {e}")
            raise WebhookError(f"Failed to process payment webhook: {str(e)}")
    
    @staticmethod
    def _process_subscription_payment_completed(payload, checkout_session):
        """Process completed subscription payment webhook from external service"""
        try:
            payment_data = payload.get('payment', {})
            external_reference = payment_data.get('external_reference')
            
            # Update checkout session
            checkout_session.mark_as_completed(external_reference)
            
            # Update subscription based on action type
            subscription = checkout_session.subscription
            
            if checkout_session.action_type == 'upgrade':
                # Handle upgrade
                subscription.plan = checkout_session.plan
                subscription.status = 'active'
                subscription.current_period_start = timezone.now()
                subscription.current_period_end = timezone.now() + timedelta(days=30)
                subscription.next_billing_date = timezone.now() + timedelta(days=30)
                subscription.last_payment_amount = checkout_session.amount
                subscription.last_payment_date = timezone.now()
                subscription.save()
                
            elif checkout_session.action_type == 'renewal':
                # Handle renewal
                subscription.status = 'active'
                subscription.current_period_start = subscription.next_billing_date or subscription.current_period_end
                subscription.current_period_end = subscription.current_period_start + timedelta(days=30)
                subscription.next_billing_date = subscription.current_period_end
                subscription.last_payment_amount = checkout_session.amount
                subscription.last_payment_date = timezone.now()
                subscription.save()
                
                # Mark renewal invoice as paid
                renewal_invoice_id = checkout_session.metadata.get('renewal_invoice_id')
                if renewal_invoice_id:
                    try:
                        renewal_invoice = Invoice.objects.get(id=renewal_invoice_id)
                        renewal_invoice.status = 'paid'
                        renewal_invoice.paid_at = timezone.now()
                        renewal_invoice.notes += f" - Paid via checkout session {checkout_session.checkout_session_id}"
                        renewal_invoice.save()
                        logger.info(f"Marked renewal invoice {renewal_invoice.invoice_number} as paid")
                    except Invoice.DoesNotExist:
                        logger.warning(f"Renewal invoice {renewal_invoice_id} not found")
            
            # Create payment record
            payment = SubscriptionPayment.objects.create(
                tenant=checkout_session.tenant,
                subscription=subscription,
                amount=checkout_session.amount,
                currency=checkout_session.currency,
                status='completed',
                payment_method='stripe',
                external_reference=external_reference,
                paid_at=timezone.now(),
                notes=f'{checkout_session.action_type.title()} payment - Session: {checkout_session.checkout_session_id}'
            )
            
            # Generate invoice (for upgrades) or use existing renewal invoice
            if checkout_session.action_type == 'upgrade':
                invoice_data = BillingService.generate_invoice(subscription, timezone.now().date())
                invoice = Invoice.objects.create(
                    invoice_number=f"INV-{checkout_session.action_type.upper()}-{str(subscription.tenant.id)[:8]}-{timezone.now().strftime('%Y%m%d%H%M%S')}",
                    tenant=checkout_session.tenant,
                    subscription=subscription,
                    billing_date=invoice_data['billing_date'],
                    due_date=invoice_data['due_date'],
                    billing_period_start=invoice_data['billing_period']['start'],
                    billing_period_end=invoice_data['billing_period']['end'],
                    subtotal=invoice_data['summary']['subtotal'],
                    discount_amount=invoice_data['summary']['discount'],
                    tax_amount=invoice_data['summary']['tax'],
                    total_amount=invoice_data['summary']['total'],
                    currency=invoice_data['currency'],
                    status='paid',
                    generated_by_task=False,
                    paid_at=timezone.now(),
                    line_items_data={'line_items': invoice_data['line_items']},
                    notes=f'{checkout_session.action_type.title()} invoice - Session: {checkout_session.checkout_session_id}'
                )
            else:
                # For renewals, the invoice was already created and marked as paid above
                invoice = None
            
            logger.info(f"Payment {payment.id} marked as completed via webhook for session {checkout_session.checkout_session_id}")
            
            return {'status': 'processed', 'message': 'Payment completion processed successfully'}
            
        except Exception as e:
            logger.error(f"Failed to process payment completion webhook: {e}")
            return {'status': 'error', 'message': str(e)}
    
    @staticmethod
    def _process_subscription_payment_failed(payload, checkout_session):
        """Process failed subscription payment webhook from external service"""
        try:
            failure_reason = payload.get('failure_reason', 'Payment failed')
            
            # Update checkout session
            checkout_session.mark_as_failed()
            
            logger.info(f"Payment failed for session {checkout_session.checkout_session_id}: {failure_reason}")
            
            return {'status': 'processed', 'message': 'Payment failure processed successfully'}
            
        except Exception as e:
            logger.error(f"Failed to process payment failure webhook: {e}")
            return {'status': 'error', 'message': str(e)}


class CheckoutSessionService:
    """Service for handling checkout session operations"""

    @staticmethod
    def is_renewal_allowed(subscription):
        """
        Check if renewal is allowed for a subscription
        Renewals are ONLY allowed when a renewal invoice exists (created 10 days before expiry)
        
        Args:
            subscription: TenantSubscription instance
            
        Returns:
            dict: {'allowed': bool, 'reason': str, 'invoice': Invoice or None}
        """
        try:
            # Check if subscription is active
            if subscription.status != 'active':
                return {
                    'allowed': False,
                    'reason': f'Subscription is not active (status: {subscription.status})',
                    'invoice': None
                }
            
            # Check if subscription is expiring within 10 days
            days_to_expiry = (subscription.current_period_end.date() - timezone.now().date()).days
            
            if days_to_expiry > 10:
                return {
                    'allowed': False,
                    'reason': f'Renewal not yet available. Subscription expires in {days_to_expiry} days. Renewal invoices are generated 10 days before expiry.',
                    'invoice': None
                }
            
            if days_to_expiry < 0:
                return {
                    'allowed': False,
                    'reason': 'Subscription has already expired. Please contact support.',
                    'invoice': None
                }
            
            # Look for renewal invoice
            renewal_invoice = Invoice.objects.filter(
                tenant=subscription.tenant,
                subscription=subscription,
                status='draft',
                notes__icontains='Renewal invoice - 10 days before expiry'
            ).first()
            
            if not renewal_invoice:
                return {
                    'allowed': False,
                    'reason': 'No renewal invoice found. Renewal invoices are automatically generated 10 days before expiry.',
                    'invoice': None
                }
            
            return {
                'allowed': True,
                'reason': 'Renewal allowed - renewal invoice exists',
                'invoice': renewal_invoice
            }
            
        except Exception as e:
            logger.error(f"Error checking renewal allowance: {e}")
            return {
                'allowed': False,
                'reason': 'Error checking renewal status',
                'invoice': None
            }

    @staticmethod
    def create_checkout_session(tenant, subscription, action_type, plan=None, amount=None,
                               billing_cycle='monthly', coupon_code=None, renewal_type='standard', payment_method='stripe'):
        """
        Create a new checkout session
        
        Args:
            tenant: Tenant instance
            subscription: TenantSubscription instance
            action_type: 'upgrade' or 'renewal'
            plan: SubscriptionPlan instance (required for upgrade)
            amount: Optional amount (if not provided, will be calculated)
            billing_cycle: 'monthly' or 'annual'
            coupon_code: Optional coupon code
            renewal_type: 'standard' or 'early'
            
        Returns:
            CheckoutSession: Created checkout session
            
        Raises:
            ValueError: If validation fails
        """
        try:
            # Validate action type
            if action_type not in ['upgrade', 'renewal']:
                raise ValueError("Invalid action_type. Must be 'upgrade' or 'renewal'")
            
            # Handle upgrade action
            if action_type == 'upgrade':
                if not plan:
                    raise ValueError("Plan is required for upgrade action")
                
                # Calculate amount if not provided
                if not amount:
                    pricing = BillingService.calculate_plan_pricing(
                        subscription, plan, billing_cycle, coupon_code
                    )
                    amount = Decimal(pricing['total_amount'])
                
                # Create checkout session for upgrade
                checkout_session_id = f"cs_{str(uuid.uuid4())[:16]}"
                expires_at = timezone.now() + timedelta(hours=1)
                
                metadata = {
                    'billing_cycle': billing_cycle,
                    'coupon_code': coupon_code,
                    'renewal_type': renewal_type
                }
                
                checkout_session = CheckoutSession.objects.create(
                    checkout_session_id=checkout_session_id,
                    tenant=tenant,
                    subscription=subscription,
                    action_type=action_type,
                    plan=plan,
                    amount=amount,
                    currency='USD',
                    status='pending',
                    payment_method=payment_method,
                    expires_at=expires_at,
                    metadata=metadata
                )
                
                logger.info(f"Created upgrade checkout session {checkout_session_id}")
                return checkout_session
            
            # Handle renewal action
            elif action_type == 'renewal':
                # Check if renewal is allowed
                renewal_check = CheckoutSessionService.is_renewal_allowed(subscription)
                
                if not renewal_check['allowed']:
                    raise ValueError(renewal_check['reason'])
                
                # Use the renewal invoice amount
                renewal_invoice = renewal_check['invoice']
                amount = renewal_invoice.total_amount
                
                # Create checkout session for renewal
                checkout_session_id = f"cs_{str(uuid.uuid4())[:16]}"
                expires_at = timezone.now() + timedelta(hours=1)
                
                metadata = {
                    'billing_cycle': billing_cycle,
                    'coupon_code': coupon_code,
                    'renewal_type': renewal_type,
                    'renewal_invoice_id': str(renewal_invoice.id),
                    'renewal_invoice_number': renewal_invoice.invoice_number
                }
                
                checkout_session = CheckoutSession.objects.create(
                    checkout_session_id=checkout_session_id,
                    tenant=tenant,
                    subscription=subscription,
                    action_type=action_type,
                    plan=subscription.plan,  # Same plan for renewal
                    amount=amount,
                    currency='USD',
                    status='pending',
                    payment_method=payment_method,
                    expires_at=expires_at,
                    metadata=metadata
                )
                
                logger.info(f"Created renewal checkout session {checkout_session_id} with invoice {renewal_invoice.invoice_number}")
                return checkout_session
                
        except Exception as e:
            logger.error(f"Failed to create checkout session: {e}")
            raise ValueError(f"Failed to create checkout session: {str(e)}")

    @staticmethod
    def get_checkout_session(checkout_session_id):
        """
        Get checkout session by ID
        
        Args:
            checkout_session_id: Checkout session ID
            
        Returns:
            CheckoutSession: Checkout session instance
            
        Raises:
            ValueError: If checkout session not found
        """
        try:
            checkout_session = CheckoutSession.objects.get(checkout_session_id=checkout_session_id)
            
            # Check if expired
            if checkout_session.is_expired and checkout_session.status == 'pending':
                checkout_session.mark_as_expired()
            
            return checkout_session
            
        except CheckoutSession.DoesNotExist:
            raise ValueError(f"Checkout session not found: {checkout_session_id}")

    @staticmethod
    def process_payment(checkout_session, payment_method, payment_details=None):
        """
        Process payment for checkout session through microservice payment gateway
        
        Args:
            checkout_session: CheckoutSession instance
            payment_method: Payment method ('wallet', 'mpesa', 'card')
            payment_details: Payment method specific details
            
        Returns:
            dict: Payment processing result
            
        Raises:
            ValueError: If validation fails
            PaymentServiceError: If payment processing fails
        """
        try:
            # Validate checkout session status
            if checkout_session.status != 'pending':
                raise ValueError(f"Cannot process payment for session in {checkout_session.status} status")
            
            # Check if expired
            if checkout_session.is_expired:
                checkout_session.mark_as_expired()
                raise ValueError("Checkout session has expired")
            
            # Generate payment intent ID
            payment_intent_id = f"pi_{uuid.uuid4().hex[:16]}"
            
            # Mark as processing
            checkout_session.mark_as_processing(payment_intent_id)
            
            # Use microservice payment client
            payment_service = create_payment_service()
            
            # Get customer information
            customer_phone = getattr(checkout_session.tenant, 'phone', None)
            customer_email = getattr(checkout_session.tenant, 'email', None)
            customer_id = f"tenant_{checkout_session.tenant.id}"
            
            # Process payment based on method
            if payment_method == 'wallet':
                if not customer_phone or not customer_email:
                    raise ValueError("Phone number and email are required for wallet payments")
                
                result = payment_service.process_wallet_payment(
                    order_id=f"cs_{checkout_session.checkout_session_id}",
                    amount=float(checkout_session.amount),
                    customer_phone=customer_phone,
                    customer_email=customer_email,
                    customer_id=customer_id,
                    description=f"Checkout payment for {checkout_session.action_type}"
                )
                
            elif payment_method == 'mpesa':
                if not customer_phone:
                    raise ValueError("Phone number is required for M-Pesa payments")
                
                result = payment_service.process_mpesa_payment(
                    order_id=f"cs_{checkout_session.checkout_session_id}",
                    amount=float(checkout_session.amount),
                    customer_phone=customer_phone,
                    customer_id=customer_id,
                    description=f"M-Pesa payment for {checkout_session.action_type}"
                )
                
            elif payment_method == 'card':
                if not customer_email:
                    raise ValueError("Email is required for card payments")
                
                result = payment_service.process_card_payment(
                    order_id=f"cs_{checkout_session.checkout_session_id}",
                    amount=float(checkout_session.amount),
                    customer_email=customer_email,
                    customer_id=customer_id,
                    description=f"Card payment for {checkout_session.action_type}"
                )
            
            # Handle payment response
            processed_result = payment_service.handle_payment_response(result)
            
            if processed_result['status'] == 'completed':
                # Payment completed immediately (wallet payments)
                checkout_session.mark_as_completed()
                checkout_session.external_reference = processed_result.get('external_reference')
                checkout_session.save()
                
                return {
                    'status': 'completed',
                    'message': 'Payment completed successfully',
                    'payment_intent_id': payment_intent_id,
                    'checkout_session_id': checkout_session.checkout_session_id,
                    'external_reference': processed_result.get('external_reference')
                }
                
            elif processed_result['status'] == 'processing':
                # Payment is being processed (M-Pesa payments)
                checkout_session.external_reference = processed_result.get('external_reference')
                checkout_session.save()
                
                return {
                    'status': 'processing',
                    'message': 'Payment is being processed',
                    'payment_intent_id': payment_intent_id,
                    'checkout_session_id': checkout_session.checkout_session_id,
                    'external_reference': processed_result.get('external_reference'),
                    'action_required': 'wait_for_webhook'
                }
                
            else:
                # Payment failed
                checkout_session.mark_as_failed()
                return {
                    'status': 'failed',
                    'message': processed_result.get('message', 'Payment failed'),
                    'checkout_session_id': checkout_session.checkout_session_id,
                    'error_code': processed_result.get('error_code')
                }
                
        except PaymentGatewayError as e:
            logger.error(f"Payment gateway error: {e}")
            checkout_session.mark_as_failed()
            raise PaymentServiceError(f"Payment gateway error: {str(e)}")
        except Exception as e:
            logger.error(f"Failed to process payment: {e}")
            checkout_session.mark_as_failed()
            raise PaymentServiceError(f"Failed to process payment: {str(e)}")

    @staticmethod
    def get_checkout_session_status(checkout_session_id):
        """
        Get checkout session status from external payment gateway
        
        Args:
            checkout_session_id: Checkout session ID
            
        Returns:
            dict: Status information
        """
        try:
            # Get local checkout session
            checkout_session = CheckoutSessionService.get_checkout_session(checkout_session_id)
            
            # Get status from external payment gateway
            payment_service = SubscriptionPaymentService()
            external_status = payment_service.get_checkout_session_status(checkout_session_id)
            
            return {
                'checkout_session_id': checkout_session_id,
                'local_status': checkout_session.status,
                'external_status': external_status.get('status'),
                'payment_intent_id': checkout_session.payment_intent_id,
                'external_reference': checkout_session.external_reference,
                'amount': float(checkout_session.amount),
                'currency': checkout_session.currency,
                'action_type': checkout_session.action_type,
                'expires_at': checkout_session.expires_at.isoformat(),
                'created_at': checkout_session.created_at.isoformat(),
                'updated_at': checkout_session.updated_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get checkout session status: {e}")
            return {
                'checkout_session_id': checkout_session_id,
                'error': str(e)
            }

    @staticmethod
    def cancel_checkout_session(checkout_session_id):
        """
        Cancel a checkout session
        
        Args:
            checkout_session_id: Checkout session ID
            
        Returns:
            dict: Cancellation result
        """
        try:
            checkout_session = CheckoutSessionService.get_checkout_session(checkout_session_id)
            
            if checkout_session.status not in ['pending', 'processing']:
                return {
                    'status': 'error',
                    'message': f'Cannot cancel session in {checkout_session.status} status'
                }
            
            # Cancel in external payment gateway
            payment_service = SubscriptionPaymentService()
            external_result = payment_service.cancel_checkout_session(checkout_session_id)
            
            # Update local status
            checkout_session.status = 'canceled'
            checkout_session.save()
            
            return {
                'status': 'success',
                'message': 'Checkout session canceled successfully',
                'checkout_session_id': checkout_session_id
            }
            
        except Exception as e:
            logger.error(f"Failed to cancel checkout session: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    @staticmethod
    def get_checkout_session_status(checkout_session_id):
        """
        Get checkout session status from external payment gateway
        
        Args:
            checkout_session_id: Checkout session ID
            
        Returns:
            dict: Status information
        """
        try:
            # Get local checkout session
            checkout_session = CheckoutSessionService.get_checkout_session(checkout_session_id)
            
            # Get status from external payment gateway
            payment_service = SubscriptionPaymentService()
            external_status = payment_service.get_checkout_session_status(checkout_session_id)
            
            return {
                'checkout_session_id': checkout_session_id,
                'local_status': checkout_session.status,
                'external_status': external_status.get('status'),
                'payment_intent_id': checkout_session.payment_intent_id,
                'external_reference': checkout_session.external_reference,
                'amount': float(checkout_session.amount),
                'currency': checkout_session.currency,
                'action_type': checkout_session.action_type,
                'expires_at': checkout_session.expires_at.isoformat(),
                'created_at': checkout_session.created_at.isoformat(),
                'updated_at': checkout_session.updated_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to get checkout session status: {e}")
            return {
                'checkout_session_id': checkout_session_id,
                'error': str(e)
            }

    @staticmethod
    def cancel_checkout_session(checkout_session_id):
        """
        Cancel a checkout session
        
        Args:
            checkout_session_id: Checkout session ID
            
        Returns:
            dict: Cancellation result
        """
        try:
            checkout_session = CheckoutSessionService.get_checkout_session(checkout_session_id)
            
            if checkout_session.status not in ['pending', 'processing']:
                return {
                    'status': 'error',
                    'message': f'Cannot cancel session in {checkout_session.status} status'
                }
            
            # Cancel in external payment gateway
            payment_service = SubscriptionPaymentService()
            external_result = payment_service.cancel_checkout_session(checkout_session_id)
            
            # Update local status
            checkout_session.status = 'canceled'
            checkout_session.save()
            
            return {
                'status': 'success',
                'message': 'Checkout session canceled successfully',
                'checkout_session_id': checkout_session_id
            }
            
        except Exception as e:
            logger.error(f"Failed to cancel checkout session: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }

    @staticmethod
    def validate_checkout_session(checkout_session):
        """
        Validate checkout session
        
        Args:
            checkout_session: CheckoutSession instance
            
        Returns:
            dict: {'valid': bool, 'error': str}
        """
        if not checkout_session:
            logger.warning("❌ Checkout session validation failed: session not found")
            return {'valid': False, 'error': 'Checkout session not found'}
        
        if checkout_session.is_expired:
            logger.warning(f"❌ Checkout session validation failed: session expired (expires_at: {checkout_session.expires_at})")
            return {'valid': False, 'error': 'Checkout session expired'}
        
        if checkout_session.status not in ['pending', 'processing']:
            logger.warning(f"❌ Checkout session validation failed: status is '{checkout_session.status}', expected 'pending' or 'processing'")
            return {'valid': False, 'error': f'Checkout session is not in valid state for processing (status: {checkout_session.status})'}
        
        logger.info(f"✅ Checkout session validation passed: {checkout_session.checkout_session_id}")
        return {'valid': True, 'error': None}

    @staticmethod
    def cleanup_expired_sessions():
        """
        Clean up expired checkout sessions
        
        Returns:
            int: Number of sessions cleaned up
        """
        try:
            expired_sessions = CheckoutSession.objects.filter(
                status='pending',
                expires_at__lt=timezone.now()
            )
            
            count = expired_sessions.count()
            expired_sessions.update(status='expired')
            
            logger.info(f"Cleaned up {count} expired checkout sessions")
            return count
            
        except Exception as e:
            logger.error(f"Error cleaning up expired sessions: {e}")
            return 0

    @staticmethod
    def get_checkout_sessions_for_tenant(tenant, status=None, action_type=None, limit=50):
        """
        Get checkout sessions for a tenant
        
        Args:
            tenant: Tenant instance
            status: Optional status filter
            action_type: Optional action type filter
            limit: Maximum number of sessions to return
            
        Returns:
            QuerySet: Checkout sessions
        """
        queryset = CheckoutSession.objects.filter(tenant=tenant)
        
        if status:
            queryset = queryset.filter(status=status)
        
        if action_type:
            queryset = queryset.filter(action_type=action_type)
        
        return queryset.order_by('-created_at')[:limit]

    @staticmethod
    def get_checkout_sessions_for_subscription(subscription, status=None, limit=20):
        """
        Get checkout sessions for a subscription
        
        Args:
            subscription: TenantSubscription instance
            status: Optional status filter
            limit: Maximum number of sessions to return
            
        Returns:
            QuerySet: Checkout sessions
        """
        queryset = CheckoutSession.objects.filter(subscription=subscription)
        
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-created_at')[:limit]

    @staticmethod
    def create_checkout_session_via_gateway(tenant, subscription, action_type, plan=None, amount=None, metadata=None):
        """
        Create checkout session via external payment gateway
        
        Args:
            tenant: Tenant instance
            subscription: TenantSubscription instance
            action_type: 'upgrade' or 'renewal'
            plan: SubscriptionPlan instance (required for upgrade)
            amount: Payment amount
            metadata: Additional metadata
            
        Returns:
            dict: Gateway response with checkout session details
        """
        try:
            # Validate inputs
            if action_type not in ['upgrade', 'renewal']:
                raise ValueError("Invalid action_type. Must be 'upgrade' or 'renewal'")
            
            if action_type == 'upgrade' and not plan:
                raise ValueError("Plan is required for upgrade action")
            
            # Prepare data for external gateway
            gateway_data = {
                'subscription_id': str(subscription.id),
                'action_type': action_type,
                'amount': float(amount) if amount else None,
                'currency': 'USD',
                'metadata': metadata or {}
            }
            
            # Add plan_id for upgrades
            if action_type == 'upgrade' and plan:
                gateway_data['plan_id'] = str(plan.id)
            
            # Create checkout session via external gateway
            payment_service = SubscriptionPaymentService()
            gateway_response = payment_service.create_checkout_session(gateway_data)
            
            if gateway_response.get('status') == 'success':
                # Create local checkout session record
                checkout_session_data = gateway_response.get('checkout_session', {})
                
                checkout_session = CheckoutSession.objects.create(
                    checkout_session_id=checkout_session_data.get('checkout_session_id'),
                    tenant=tenant,
                    subscription=subscription,
                    action_type=action_type,
                    plan=plan,
                    amount=Decimal(str(checkout_session_data.get('amount', 0))),
                    currency=checkout_session_data.get('currency', 'USD'),
                    status='pending',
                    expires_at=timezone.now() + timedelta(hours=1),
                    metadata=metadata or {}
                )
                
                logger.info(f"Created checkout session via gateway: {checkout_session.checkout_session_id}")
                return gateway_response
            else:
                raise PaymentServiceError(f"Failed to create checkout session via gateway: {gateway_response.get('message')}")
                
        except Exception as e:
            logger.error(f"Failed to create checkout session via gateway: {e}")
            raise PaymentServiceError(f"Failed to create checkout session via gateway: {str(e)}")

    @staticmethod
    def get_checkout_sessions_for_tenant(tenant, status=None, action_type=None, limit=50):
        """
        Get checkout sessions for a tenant
        
        Args:
            tenant: Tenant instance
            status: Optional status filter
            action_type: Optional action type filter
            limit: Maximum number of sessions to return
            
        Returns:
            QuerySet: Checkout sessions
        """
        queryset = CheckoutSession.objects.filter(tenant=tenant)
        
        if status:
            queryset = queryset.filter(status=status)
        
        if action_type:
            queryset = queryset.filter(action_type=action_type)
        
        return queryset.order_by('-created_at')[:limit]

    @staticmethod
    def get_checkout_sessions_for_subscription(subscription, status=None, limit=20):
        """
        Get checkout sessions for a subscription
        
        Args:
            subscription: TenantSubscription instance
            status: Optional status filter
            limit: Maximum number of sessions to return
            
        Returns:
            QuerySet: Checkout sessions
        """
        queryset = CheckoutSession.objects.filter(subscription=subscription)
        
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-created_at')[:limit]


class PaymentServiceError(Exception):
    """Custom exception for payment service errors"""
    pass


class WebhookError(Exception):
    """Custom exception for webhook errors"""
    pass