# Signal-Based Subscription Upgrade Implementation

## Overview

This document describes the implementation of signal-based subscription upgrades that automatically handle subscription updates when checkout sessions are completed.

## Implementation Details

### 1. Signal Handler (`core/signals.py`)

The signal handler automatically processes subscription updates when a `CheckoutSession` is marked as completed:

```python
@receiver(post_save, sender=CheckoutSession)
def handle_checkout_session_completion(sender, instance, created, **kwargs):
    """
    Handle subscription updates when checkout session is completed
    """
    # Only process when status changes to 'completed' and not a new creation
    if instance.status == 'completed' and not created:
        logger.info(f"🎯 Processing completed checkout session: {instance.checkout_session_id}")

        try:
            if instance.action_type == 'upgrade':
                _handle_subscription_upgrade(instance)
            elif instance.action_type == 'renewal':
                _handle_subscription_renewal(instance)
            else:
                logger.warning(f"Unknown action type: {instance.action_type}")

        except Exception as e:
            logger.error(f"❌ Error processing checkout session completion: {e}")
            # Optionally mark session as failed
            instance.mark_as_failed()
```

### 2. Subscription Upgrade Handler

```python
def _handle_subscription_upgrade(checkout_session):
    """Handle subscription upgrade"""
    logger.info(f"🔄 Processing subscription upgrade for session: {checkout_session.checkout_session_id}")

    # Get the new plan
    if not checkout_session.plan:
        logger.error("No plan specified for upgrade")
        return

    # Update subscription
    subscription = checkout_session.subscription
    subscription.plan = checkout_session.plan
    subscription.status = 'active'
    subscription.current_period_start = timezone.now()
    subscription.current_period_end = timezone.now() + timedelta(days=30)
    subscription.next_billing_date = timezone.now() + timedelta(days=30)
    subscription.last_payment_amount = checkout_session.amount
    subscription.last_payment_date = timezone.now()
    subscription.save()

    logger.info(f"✅ Subscription upgraded to {checkout_session.plan.name}")

    # Generate invoice
    _create_upgrade_invoice(checkout_session, subscription)

    # Create payment record
    _create_payment_record(checkout_session, subscription)
```

### 3. Subscription Renewal Handler

```python
def _handle_subscription_renewal(checkout_session):
    """Handle subscription renewal"""
    logger.info(f"🔄 Processing subscription renewal for session: {checkout_session.checkout_session_id}")

    # Update subscription dates
    subscription = checkout_session.subscription
    old_period_end = subscription.current_period_end
    subscription.current_period_start = subscription.next_billing_date or subscription.current_period_end
    subscription.current_period_end = subscription.current_period_start + timedelta(days=30)
    subscription.next_billing_date = subscription.current_period_end
    subscription.status = 'active'
    subscription.last_payment_amount = checkout_session.amount
    subscription.last_payment_date = timezone.now()
    subscription.save()

    logger.info(f"✅ Subscription renewed until {subscription.current_period_end}")

    # Generate invoice
    _create_renewal_invoice(checkout_session, subscription)

    # Create payment record
    _create_payment_record(checkout_session, subscription)
```

### 4. Signal Registration (`core/apps.py`)

```python
class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'core'

    def ready(self):
        import core.signals  # Import signals when app is ready
```

## Benefits of Signal-Based Approach

### 1. **Separation of Concerns**

- Payment confirmation only handles payment verification
- Subscription updates happen automatically via signals
- Each component has a single responsibility

### 2. **Reusability**

- Same upgrade logic triggers for:
  - Manual confirmation
  - Webhook confirmations
  - Admin manual completions
  - Any other completion method

### 3. **Maintainability**

- Upgrade logic is centralized in signal handlers
- Easy to add new completion triggers
- Easy to modify upgrade behavior

### 4. **Extensibility**

- Easy to add new signal handlers for different events
- Can add email notifications, audit logs, etc.
- Can handle complex business logic

### 5. **Error Handling**

- Centralized error handling in signal handlers
- Can retry failed operations
- Better logging and monitoring

## Usage Flow

### 1. **Payment Confirmation Endpoint**

The confirmation endpoint is now simplified to just verify payment and mark the session as completed:

```python
@api_view(['POST'])
def confirm_unified_payment(request):
    """Confirm payment for unified checkout session using signal-based approach"""

    # ... validation logic ...

    # Verify payment status
    payment_verified = _verify_payment_status(checkout_session, transaction_id)

    if not payment_verified:
        return Response({'error': 'Payment verification failed'}, status=status.HTTP_400_BAD_REQUEST)

    # Update checkout session plan if it's an upgrade
    if action_type == 'upgrade' and plan_id:
        new_plan = SubscriptionPlan.objects.get(id=plan_id, is_active=True)
        checkout_session.plan = new_plan
        checkout_session.save()

    # Mark session as completed - THIS TRIGGERS THE SIGNAL
    checkout_session.mark_as_completed(external_reference or transaction_id)

    # Get updated subscription info for response
    subscription = checkout_session.subscription
    subscription.refresh_from_db()

    return Response({
        'subscription_id': str(subscription.id),
        'action_type': action_type,
        'plan_name': subscription.plan.name,
        'status': subscription.status,
        'next_billing_date': subscription.next_billing_date.isoformat() if subscription.next_billing_date else None,
        'amount_paid': str(checkout_session.amount),
        'currency': checkout_session.currency,
        'message': f'Payment confirmed and subscription {action_type} processed successfully via signals'
    }, status=status.HTTP_200_OK)
```

### 2. **Signal Trigger**

When `checkout_session.mark_as_completed()` is called, it updates the status to 'completed', which triggers the signal handler.

### 3. **Automatic Processing**

The signal handler automatically:

- Updates the subscription plan (for upgrades)
- Updates billing periods
- Creates payment records
- Generates invoices
- Logs all activities

## Testing the Implementation

### Manual Testing

1. **Create a checkout session** with action_type='upgrade'
2. **Mark it as completed** using `checkout_session.mark_as_completed()`
3. **Verify** that the subscription is updated automatically

### Automated Testing

```python
def test_signal_implementation():
    """Test the signal-based subscription upgrade"""

    # Create a checkout session
    checkout_session = CheckoutSession.objects.create(
        checkout_session_id=f"test_signal_{timezone.now().strftime('%Y%m%d%H%M%S')}",
        tenant=tenant,
        subscription=subscription,
        action_type='upgrade',
        plan=new_plan,
        amount=29.99,
        currency='USD',
        status='pending',
        payment_method='manual',
        expires_at=timezone.now() + timedelta(hours=1)
    )

    # Mark as completed to trigger signal
    checkout_session.mark_as_completed("test_transaction_123")

    # Verify subscription was updated
    subscription.refresh_from_db()
    assert subscription.plan == new_plan
    assert subscription.status == 'active'

    # Verify payment record was created
    payment = SubscriptionPayment.objects.filter(
        external_reference="test_transaction_123"
    ).first()
    assert payment is not None
    assert payment.status == 'completed'

    # Verify invoice was created
    invoice = Invoice.objects.filter(
        notes__contains=checkout_session.checkout_session_id
    ).first()
    assert invoice is not None
    assert invoice.status == 'paid'
```

## Error Handling

The signal handlers include comprehensive error handling:

```python
try:
    if instance.action_type == 'upgrade':
        _handle_subscription_upgrade(instance)
    elif instance.action_type == 'renewal':
        _handle_subscription_renewal(instance)
    else:
        logger.warning(f"Unknown action type: {instance.action_type}")

except Exception as e:
    logger.error(f"❌ Error processing checkout session completion: {e}")
    # Optionally mark session as failed
    instance.mark_as_failed()
```

## Logging

The implementation includes detailed logging for monitoring and debugging:

- 🎯 Signal processing start
- 🔄 Subscription upgrade/renewal processing
- ✅ Successful completion
- ❌ Error handling
- 📄 Invoice creation
- 💰 Payment record creation

## Migration from Old Implementation

The old implementation had subscription update logic embedded in the confirmation endpoint. The new signal-based approach:

1. **Removes** subscription update logic from the confirmation endpoint
2. **Adds** signal handlers for automatic processing
3. **Maintains** the same API interface
4. **Improves** separation of concerns and maintainability

## Future Enhancements

The signal-based approach makes it easy to add:

1. **Email notifications** when subscriptions are upgraded
2. **Audit logging** for compliance
3. **Webhook notifications** to external systems
4. **Retry logic** for failed operations
5. **Analytics tracking** for business intelligence

## Conclusion

The signal-based implementation provides a clean, maintainable, and extensible solution for handling subscription upgrades and renewals. It follows Django best practices and makes the system more robust and easier to maintain.
