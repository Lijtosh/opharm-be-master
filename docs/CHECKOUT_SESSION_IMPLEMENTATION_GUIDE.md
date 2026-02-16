# Checkout Session Implementation Guide

## Overview

This guide provides the complete implementation for the checkout session system used in the microservice subscription payment flow. The checkout session system provides a secure, stateful way to handle subscription payments with proper webhook integration.

## 1. Checkout Session Model

### Model Definition

```python
# core/models.py
class CheckoutSession(models.Model):
    """Model to track checkout sessions for subscription payments"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('expired', 'Expired'),
        ('canceled', 'Canceled'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    checkout_session_id = models.CharField(max_length=100, unique=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    subscription = models.ForeignKey(TenantSubscription, on_delete=models.CASCADE)
    action_type = models.CharField(max_length=20, choices=[('upgrade', 'Upgrade'), ('renewal', 'Renewal')])
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.CASCADE, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='USD')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_intent_id = models.CharField(max_length=100, blank=True)
    external_reference = models.CharField(max_length=100, blank=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    metadata = models.JSONField(default=dict)

    def __str__(self):
        return f"{self.tenant.name} - {self.action_type} - {self.status}"

    class Meta:
        ordering = ['-created_at']

    @property
    def is_expired(self):
        """Check if the checkout session has expired"""
        return timezone.now() > self.expires_at

    def mark_as_processing(self, payment_intent_id):
        """Mark session as processing"""
        self.status = 'processing'
        self.payment_intent_id = payment_intent_id
        self.save()

    def mark_as_completed(self, external_reference=None):
        """Mark session as completed"""
        self.status = 'completed'
        if external_reference:
            self.external_reference = external_reference
        self.save()

    def mark_as_failed(self):
        """Mark session as failed"""
        self.status = 'failed'
        self.save()

    def mark_as_expired(self):
        """Mark session as expired"""
        self.status = 'expired'
        self.save()
```

## 2. Checkout Session Service

### Service Implementation

```python
# core/services.py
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

            # Check if subscription is expiring soon (within 10 days)
            days_until_expiry = (subscription.current_period_end - timezone.now()).days

            if days_until_expiry > 10:
                return {
                    'allowed': False,
                    'reason': f'Renewal not yet available (expires in {days_until_expiry} days)',
                    'invoice': None
                }

            # Check if renewal invoice exists
            try:
                renewal_invoice = Invoice.objects.filter(
                    subscription=subscription,
                    status='sent',
                    generated_by_task=True
                ).latest('created_at')

                return {
                    'allowed': True,
                    'reason': 'Renewal invoice exists',
                    'invoice': renewal_invoice
                }

            except Invoice.DoesNotExist:
                return {
                    'allowed': False,
                    'reason': 'No renewal invoice found',
                    'invoice': None
                }

        except Exception as e:
            logger.error(f"Error checking renewal allowance: {e}")
            return {
                'allowed': False,
                'reason': f'Error checking renewal: {str(e)}',
                'invoice': None
            }

    @staticmethod
    def create_checkout_session(tenant, subscription, action_type, amount, currency='USD', plan=None, metadata=None):
        """
        Create a new checkout session

        Args:
            tenant: Tenant instance
            subscription: TenantSubscription instance
            action_type: 'upgrade' or 'renewal'
            amount: Payment amount
            currency: Currency code
            plan: SubscriptionPlan instance (required for upgrades)
            metadata: Additional metadata

        Returns:
            CheckoutSession: Created checkout session
        """
        try:
            # Validate action type
            if action_type not in ['upgrade', 'renewal']:
                raise ValueError(f"Invalid action_type: {action_type}")

            # Validate subscription belongs to tenant
            if subscription.tenant != tenant:
                raise ValueError("Subscription does not belong to tenant")

            # Handle upgrade action
            if action_type == 'upgrade':
                if not plan:
                    raise ValueError("Plan is required for upgrade action")

                # Check if subscription is active
                if subscription.status != 'active':
                    raise ValueError(f"Cannot upgrade inactive subscription (status: {subscription.status})")

                # Check if plan is different from current
                if subscription.plan == plan:
                    raise ValueError("Cannot upgrade to the same plan")

            # Handle renewal action
            elif action_type == 'renewal':
                renewal_check = CheckoutSessionService.is_renewal_allowed(subscription)
                if not renewal_check['allowed']:
                    raise ValueError(renewal_check['reason'])

                # Add renewal invoice to metadata
                if metadata is None:
                    metadata = {}
                metadata['renewal_invoice_id'] = renewal_check['invoice'].id

            # Generate checkout session ID
            checkout_session_id = f"cs_{uuid.uuid4().hex[:16]}"

            # Set expiration (30 minutes from now)
            expires_at = timezone.now() + timedelta(minutes=30)

            # Create checkout session
            checkout_session = CheckoutSession.objects.create(
                checkout_session_id=checkout_session_id,
                tenant=tenant,
                subscription=subscription,
                action_type=action_type,
                plan=plan,
                amount=amount,
                currency=currency,
                expires_at=expires_at,
                metadata=metadata or {}
            )

            logger.info(f"Created checkout session {checkout_session_id} for {action_type}")
            return checkout_session

        except Exception as e:
            logger.error(f"Failed to create checkout session: {e}")
            raise

    @staticmethod
    def get_checkout_session(checkout_session_id):
        """
        Get checkout session by ID

        Args:
            checkout_session_id: Checkout session ID

        Returns:
            CheckoutSession: Checkout session instance
        """
        try:
            checkout_session = CheckoutSession.objects.get(
                checkout_session_id=checkout_session_id
            )

            # Check if expired
            if checkout_session.is_expired and checkout_session.status == 'pending':
                checkout_session.mark_as_expired()

            return checkout_session

        except CheckoutSession.DoesNotExist:
            raise ValueError(f"Checkout session not found: {checkout_session_id}")

    @staticmethod
    def process_payment(checkout_session, payment_method, payment_details=None):
        """
        Process payment for checkout session

        Args:
            checkout_session: CheckoutSession instance
            payment_method: Payment method ('wallet', 'mpesa', 'card')
            payment_details: Payment method specific details

        Returns:
            dict: Payment processing result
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

            # Process payment through external service
            payment_service = SubscriptionPaymentService()

            payment_result = payment_service.process_subscription_payment(
                checkout_session=checkout_session,
                payment_method=payment_method,
                payment_details=payment_details or {}
            )

            if payment_result.get('status') == 'success':
                # Payment successful - webhook will handle completion
                return {
                    'status': 'processing',
                    'message': 'Payment is being processed',
                    'payment_intent_id': payment_intent_id,
                    'checkout_session_id': checkout_session.checkout_session_id
                }
            else:
                # Payment failed
                checkout_session.mark_as_failed()
                return {
                    'status': 'failed',
                    'message': payment_result.get('message', 'Payment failed'),
                    'checkout_session_id': checkout_session.checkout_session_id
                }

        except Exception as e:
            logger.error(f"Failed to process payment: {e}")
            checkout_session.mark_as_failed()
            raise

    @staticmethod
    def cleanup_expired_sessions():
        """
        Clean up expired checkout sessions
        This should be run periodically via Celery task
        """
        try:
            expired_sessions = CheckoutSession.objects.filter(
                status='pending',
                expires_at__lt=timezone.now()
            )

            for session in expired_sessions:
                session.mark_as_expired()

            logger.info(f"Cleaned up {expired_sessions.count()} expired checkout sessions")

        except Exception as e:
            logger.error(f"Failed to cleanup expired sessions: {e}")
```

## 3. API Endpoints

### Serializers

```python
# core/serializers.py
class CheckoutSessionSerializer(serializers.ModelSerializer):
    subscription = TenantSubscriptionSerializer(read_only=True)
    plan = SubscriptionPlanSerializer(read_only=True)

    class Meta:
        model = CheckoutSession
        fields = [
            'id', 'checkout_session_id', 'tenant', 'subscription', 'action_type',
            'plan', 'amount', 'currency', 'status', 'payment_intent_id',
            'external_reference', 'expires_at', 'created_at', 'updated_at', 'metadata'
        ]
        read_only_fields = [
            'id', 'checkout_session_id', 'tenant', 'subscription', 'status',
            'payment_intent_id', 'external_reference', 'created_at', 'updated_at'
        ]

class CreateCheckoutSessionSerializer(serializers.Serializer):
    subscription_id = serializers.CharField(help_text="Your subscription ID")
    action_type = serializers.ChoiceField(
        choices=[('upgrade', 'Upgrade'), ('renewal', 'Renewal')],
        help_text="Type of action"
    )
    plan_id = serializers.UUIDField(
        required=False,
        help_text="Plan ID (required for upgrades)"
    )
    amount = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text="Payment amount"
    )
    currency = serializers.CharField(
        max_length=10,
        default='USD',
        help_text="Currency code"
    )
    metadata = serializers.JSONField(
        required=False,
        default=dict,
        help_text="Additional metadata"
    )

class ProcessPaymentSerializer(serializers.Serializer):
    payment_method = serializers.ChoiceField(
        choices=[('wallet', 'Wallet'), ('mpesa', 'M-Pesa'), ('card', 'Card')],
        help_text="Payment method"
    )
    payment_details = serializers.JSONField(
        required=False,
        default=dict,
        help_text="Payment method specific details"
    )
```

### Views

```python
# core/views.py
@extend_schema(
    tags=['Checkout Sessions'],
    description="ViewSet for managing checkout sessions for subscription payments"
)
class CheckoutSessionViewSet(viewsets.ModelViewSet):
    """ViewSet for managing checkout sessions"""
    serializer_class = CheckoutSessionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Get checkout sessions for current tenant"""
        return CheckoutSession.objects.filter(tenant=self.request.user.tenant)

    @extend_schema(
        summary="Create checkout session",
        description="Create a new checkout session for subscription payment",
        request=CreateCheckoutSessionSerializer,
        responses={
            201: CheckoutSessionSerializer,
            400: BAD_REQUEST_RESPONSE,
            401: UNAUTHORIZED_RESPONSE,
            500: INTERNAL_SERVER_ERROR_RESPONSE
        }
    )
    @action(detail=False, methods=['post'])
    def create(self, request):
        """Create a new checkout session"""
        try:
            serializer = CreateCheckoutSessionSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    serializer.errors,
                    status=status.HTTP_400_BAD_REQUEST
                )

            data = serializer.validated_data

            # Get subscription
            try:
                subscription = TenantSubscription.objects.get(
                    tenant=request.user.tenant,
                    id=data['subscription_id']
                )
            except TenantSubscription.DoesNotExist:
                return Response(
                    {'error': 'Subscription not found'},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Get plan for upgrades
            plan = None
            if data['action_type'] == 'upgrade':
                if not data.get('plan_id'):
                    return Response(
                        {'error': 'Plan ID is required for upgrades'},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                try:
                    plan = SubscriptionPlan.objects.get(id=data['plan_id'])
                except SubscriptionPlan.DoesNotExist:
                    return Response(
                        {'error': 'Plan not found'},
                        status=status.HTTP_404_NOT_FOUND
                    )

            # Create checkout session
            checkout_session = CheckoutSessionService.create_checkout_session(
                tenant=request.user.tenant,
                subscription=subscription,
                action_type=data['action_type'],
                amount=data['amount'],
                currency=data['currency'],
                plan=plan,
                metadata=data.get('metadata', {})
            )

            response_serializer = CheckoutSessionSerializer(checkout_session)
            return Response(
                response_serializer.data,
                status=status.HTTP_201_CREATED
            )

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Failed to create checkout session: {e}")
            return Response(
                {'error': 'Internal server error'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @extend_schema(
        summary="Process payment",
        description="Process payment for a checkout session",
        request=ProcessPaymentSerializer,
        responses={
            200: OpenApiResponse(
                description="Payment processing result",
                examples=[
                    OpenApiExample(
                        name="Processing",
                        value={
                            "status": "processing",
                            "message": "Payment is being processed",
                            "payment_intent_id": "pi_1234567890abcdef",
                            "checkout_session_id": "cs_1234567890abcdef"
                        }
                    ),
                    OpenApiExample(
                        name="Failed",
                        value={
                            "status": "failed",
                            "message": "Payment failed",
                            "checkout_session_id": "cs_1234567890abcdef"
                        }
                    )
                ]
            ),
            400: BAD_REQUEST_RESPONSE,
            401: UNAUTHORIZED_RESPONSE,
            404: OpenApiResponse(description="Checkout session not found"),
            500: INTERNAL_SERVER_ERROR_RESPONSE
        }
    )
    @action(detail=True, methods=['post'])
    def process(self, request, pk=None):
        """Process payment for checkout session"""
        try:
            # Get checkout session
            try:
                checkout_session = CheckoutSessionService.get_checkout_session(pk)
            except ValueError as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Validate ownership
            if checkout_session.tenant != request.user.tenant:
                return Response(
                    {'error': 'Checkout session not found'},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Validate request data
            serializer = ProcessPaymentSerializer(data=request.data)
            if not serializer.is_valid():
                return Response(
                    serializer.errors,
                    status=status.HTTP_400_BAD_REQUEST
                )

            data = serializer.validated_data

            # Process payment
            result = CheckoutSessionService.process_payment(
                checkout_session=checkout_session,
                payment_method=data['payment_method'],
                payment_details=data.get('payment_details', {})
            )

            return Response(result, status=status.HTTP_200_OK)

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            logger.error(f"Failed to process payment: {e}")
            return Response(
                {'error': 'Internal server error'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @extend_schema(
        summary="Get checkout session",
        description="Get checkout session details",
        responses={
            200: CheckoutSessionSerializer,
            404: OpenApiResponse(description="Checkout session not found")
        }
    )
    def retrieve(self, request, pk=None):
        """Get checkout session details"""
        try:
            checkout_session = CheckoutSessionService.get_checkout_session(pk)

            # Validate ownership
            if checkout_session.tenant != request.user.tenant:
                return Response(
                    {'error': 'Checkout session not found'},
                    status=status.HTTP_404_NOT_FOUND
                )

            serializer = CheckoutSessionSerializer(checkout_session)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_404_NOT_FOUND
            )
```

## 4. URL Configuration

```python
# core/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CheckoutSessionViewSet

router = DefaultRouter()
router.register(r'checkout-sessions', CheckoutSessionViewSet, basename='checkout-session')

urlpatterns = [
    path('', include(router.urls)),
    # ... other URLs
]
```

## 5. Celery Tasks

```python
# core/tasks.py
from celery import shared_task
from .services import CheckoutSessionService

@shared_task
def cleanup_expired_checkout_sessions():
    """Clean up expired checkout sessions"""
    CheckoutSessionService.cleanup_expired_sessions()
```

## 6. Testing

### Test Cases

```python
# tests/test_checkout_sessions.py
import pytest
from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from core.models import Tenant, TenantSubscription, SubscriptionPlan, CheckoutSession
from core.services import CheckoutSessionService

class CheckoutSessionTestCase(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(name="Test Tenant", schema_name="test")
        self.plan = SubscriptionPlan.objects.create(
            name="Test Plan",
            tier="tier1",
            price_per_month=10.00
        )
        self.subscription = TenantSubscription.objects.create(
            tenant=self.tenant,
            plan=self.plan,
            status="active",
            current_period_start=timezone.now(),
            current_period_end=timezone.now() + timedelta(days=30)
        )

    def test_create_checkout_session_upgrade(self):
        """Test creating checkout session for upgrade"""
        checkout_session = CheckoutSessionService.create_checkout_session(
            tenant=self.tenant,
            subscription=self.subscription,
            action_type='upgrade',
            amount=20.00,
            plan=self.plan
        )

        self.assertEqual(checkout_session.action_type, 'upgrade')
        self.assertEqual(checkout_session.amount, 20.00)
        self.assertEqual(checkout_session.status, 'pending')
        self.assertFalse(checkout_session.is_expired)

    def test_create_checkout_session_renewal(self):
        """Test creating checkout session for renewal"""
        # Set subscription to expire soon
        self.subscription.current_period_end = timezone.now() + timedelta(days=5)
        self.subscription.save()

        checkout_session = CheckoutSessionService.create_checkout_session(
            tenant=self.tenant,
            subscription=self.subscription,
            action_type='renewal',
            amount=10.00
        )

        self.assertEqual(checkout_session.action_type, 'renewal')
        self.assertEqual(checkout_session.amount, 10.00)
        self.assertEqual(checkout_session.status, 'pending')

    def test_checkout_session_expiration(self):
        """Test checkout session expiration"""
        checkout_session = CheckoutSessionService.create_checkout_session(
            tenant=self.tenant,
            subscription=self.subscription,
            action_type='upgrade',
            amount=20.00,
            plan=self.plan
        )

        # Set to expired
        checkout_session.expires_at = timezone.now() - timedelta(minutes=1)
        checkout_session.save()

        self.assertTrue(checkout_session.is_expired)

        # Get session should mark as expired
        session = CheckoutSessionService.get_checkout_session(checkout_session.checkout_session_id)
        self.assertEqual(session.status, 'expired')
```

## 7. Usage Examples

### Create Checkout Session

```python
# Create upgrade checkout session
checkout_session = CheckoutSessionService.create_checkout_session(
    tenant=tenant,
    subscription=subscription,
    action_type='upgrade',
    amount=50.00,
    currency='USD',
    plan=new_plan,
    metadata={
        'service_id': 'service_123',
        'customer_id': 'customer_456'
    }
)

print(f"Checkout session created: {checkout_session.checkout_session_id}")
```

### Process Payment

```python
# Process payment
result = CheckoutSessionService.process_payment(
    checkout_session=checkout_session,
    payment_method='wallet',
    payment_details={
        'wallet_id': 'wallet_123'
    }
)

if result['status'] == 'processing':
    print(f"Payment processing: {result['payment_intent_id']}")
else:
    print(f"Payment failed: {result['message']}")
```

### Handle Webhook

```python
# Webhook will automatically update checkout session status
# and process subscription changes based on action_type
```

## 8. Best Practices

### 🔐 **Security**

- Always validate checkout session ownership
- Check expiration before processing payments
- Use proper authentication and authorization
- Validate all input data

### 🔄 **State Management**

- Use proper status transitions
- Handle edge cases (expired sessions, concurrent payments)
- Implement idempotent operations
- Log all state changes

### 📊 **Monitoring**

- Track checkout session creation and completion rates
- Monitor payment processing times
- Alert on failed payments
- Log all operations for debugging

### 🧪 **Testing**

- Test all status transitions
- Test expiration handling
- Test concurrent access
- Test error scenarios
