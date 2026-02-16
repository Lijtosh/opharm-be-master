# WebSocket Subscription Checkout Implementation

This document describes the WebSocket implementation for real-time subscription checkout status updates in the pharmacy management system.

## Overview

The WebSocket implementation allows frontend clients to receive real-time updates about subscription checkout session status changes during the payment process. This provides a better user experience by eliminating the need for polling and providing immediate feedback on payment status.

## Architecture

### Components

1. **WebSocket Consumer** (`core/consumers.py`)

   - Handles WebSocket connections and message routing
   - Manages checkout session-specific rooms
   - Sends real-time status updates
   - Integrates with payment gateway status updates

2. **Routing Configuration** (`core/routing.py`)

   - Maps WebSocket URLs to consumers
   - Handles URL parameter extraction

3. **ASGI Application** (`backend/asgi.py`)

   - Configures WebSocket protocol handling
   - Integrates with Django Channels

4. **Model Integration** (`core/models.py`)

   - CheckoutSession model methods send WebSocket notifications
   - Automatic notifications on status changes
   - Proper async handling with `async_to_sync`

5. **API Endpoint** (`core/views.py`)
   - Provides WebSocket connection information to frontend clients
   - Integrates payment gateway responses with WebSocket notifications

## WebSocket URL Structure

```
ws://localhost:8001/ws/checkout/{checkout_session_id}/
```

### Parameters

- `checkout_session_id`: The unique identifier for the checkout session

## Message Types

### Incoming Messages (Client → Server)

#### Ping Message

```json
{
  "type": "ping"
}
```

**Purpose**: Health check and connection keep-alive
**Response**: Pong message

#### Get Status Message

```json
{
  "type": "get_status"
}
```

**Purpose**: Request current checkout session status
**Response**: Status update message

### Outgoing Messages (Server → Client)

#### Initial Status Message

Sent when client connects to provide current session information.

```json
{
  "type": "initial_status",
  "checkout_session_id": "cs_test_123456789",
  "status": "pending",
  "action_type": "upgrade",
  "amount": "29.99",
  "currency": "USD",
  "expires_at": "2024-01-15T10:30:00Z",
  "created_at": "2024-01-15T10:00:00Z",
  "timestamp": "2024-01-15T10:00:00Z"
}
```

#### Status Update Message

Sent when checkout session status changes.

```json
{
  "type": "status_update",
  "checkout_session_id": "cs_test_123456789",
  "status": "processing",
  "timestamp": "2024-01-15T10:30:00Z",
  "details": {
    "payment_intent_id": "tx_1234567890",
    "external_reference": "cs_test_123456789",
    "updated_at": "2024-01-15T10:30:00Z"
  }
}
```

#### Payment Status Update Message

Sent when payment gateway provides status updates.

```json
{
  "type": "payment_status_update",
  "checkout_session_id": "cs_test_123456789",
  "payment_status": "completed",
  "transaction_id": "tx_1234567890",
  "timestamp": "2024-01-15T10:30:00Z",
  "details": {
    "payment_method": "stripe",
    "amount": "29.99",
    "currency": "USD",
    "checkout_request_id": "ws_CO_1234567890",
    "merchant_request_id": "12345-12345678-1"
  },
  "message": "Payment status updated to: completed"
}
```

#### Checkout Completed Message

Sent when checkout process is successfully completed.

```json
{
  "type": "checkout_completed",
  "checkout_session_id": "cs_test_123456789",
  "subscription_id": "550e8400-e29b-41d4-a716-446655440001",
  "tenant_id": "550e8400-e29b-41d4-a716-446655440002",
  "amount": "29.99",
  "currency": "USD",
  "timestamp": "2024-01-15T10:30:00Z",
  "details": {
    "external_reference": "cs_test_123456789"
  }
}
```

#### Checkout Failed Message

Sent when checkout process fails.

```json
{
  "type": "checkout_failed",
  "checkout_session_id": "cs_test_123456789",
  "error_code": "payment_failed",
  "error_message": "Insufficient balance",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## Integration with Payment Gateway

### Payment Processing Flow

1. **Payment Initiation**: Frontend calls `/api/v1/checkout/process-payment/`
2. **Payment Gateway Processing**: Backend processes payment through microservice
3. **WebSocket Notification**: Payment status is sent via WebSocket
4. **Frontend Response**: Frontend receives real-time updates

### Payment Status Updates

The WebSocket system now integrates with the actual payment gateway to provide real-time status updates:

```python
# In core/views.py - process_unified_payment
checkout_session.update_payment_status(
    payment_status=payment_status,
    transaction_id=transaction_id,
    payment_data={
        'payment_method': payment_method,
        'amount': str(checkout_session.amount),
        'currency': checkout_session.currency,
        'checkout_request_id': result.get('data', {}).get('checkout_request_id'),
        'merchant_request_id': result.get('data', {}).get('merchant_request_id'),
        'main_transaction_id': result.get('data', {}).get('main_transaction_id')
    }
)
```

### Payment Method Specific Handling

#### M-Pesa Payments

- **Initial Status**: `processing`
- **WebSocket Updates**: Real-time status from payment gateway
- **Completion**: When payment is confirmed via webhook or polling

#### Stripe/Card Payments

- **Initial Status**: `processing`
- **WebSocket Updates**: Payment gateway status updates
- **Completion**: When payment is confirmed

#### Wallet Payments

- **Initial Status**: `completed` (immediate)
- **WebSocket Updates**: Immediate completion notification
- **No Further Updates**: Payment is instant

## Complete Payment Flow

### Normal Webhook Flow (Preferred)

```
1. Process Payment → Status: 'processing'
2. Gateway sends webhook → Status: 'completed' + Subscription updated
3. ✅ No need for manual intervention (automatic completion)
```

### Webhook Failure Flow (Manual Intervention)

```
1. Process Payment → Status: 'processing'
2. Webhook fails/not received → Status remains 'processing'
3. Manual status check → Verify with payment gateway
4. Manual confirm-payment → Update subscription + Complete checkout
5. ✅ Payment completed manually
```

## Frontend Implementation

### Enhanced Payment Flow with Manual Status Checking

```javascript
class EnhancedCheckoutFlow {
  constructor(checkoutSessionId) {
    this.checkoutSessionId = checkoutSessionId;
    this.websocket = null;
    this.transactionId = null;
    this.maxRetries = 3;
    this.retryDelay = 2000; // 2 seconds
  }

  async processPayment(paymentData) {
    try {
      // 1. Process payment
      const processResponse = await fetch("/api/v1/checkout/process-payment/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(paymentData),
      });

      const processResult = await processResponse.json();

      if (processResult.status === "success") {
        this.transactionId = processResult.data.transaction_id;

        // 2. Connect to WebSocket for real-time updates
        await this.connectWebSocket();

        // 3. Handle async payments that require webhook confirmation
        if (processResult.data.requires_webhook_confirmation) {
          await this.handleAsyncPayment();
        } else {
          // 4. For sync payments, confirm immediately
          await this.confirmPayment(processResult.data);
        }
      }
    } catch (error) {
      console.error("Payment processing failed:", error);
      throw error;
    }
  }

  async handleAsyncPayment() {
    let retries = 0;

    while (retries < this.maxRetries) {
      try {
        // Check payment status manually
        const statusResponse = await fetch(
          "/api/v1/checkout/check-payment-status/",
          {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              checkout_session_id: this.checkoutSessionId,
              transaction_id: this.transactionId,
            }),
          }
        );

        const statusResult = await statusResponse.json();

        if (statusResult.payment_status === "completed") {
          // Payment confirmed, complete the process
          await this.confirmPayment(statusResult);
          break;
        } else if (statusResult.payment_status === "failed") {
          throw new Error("Payment failed");
        } else {
          // Payment still processing, wait and retry
          retries++;
          if (retries < this.maxRetries) {
            await this.delay(this.retryDelay * retries); // Exponential backoff
          }
        }
      } catch (error) {
        console.error("Status check failed:", error);
        retries++;
        if (retries >= this.maxRetries) {
          throw new Error("Payment status check failed after maximum retries");
        }
      }
    }
  }

  async confirmPayment(paymentData) {
    try {
      const confirmResponse = await fetch("/api/v1/checkout/confirm-payment/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          checkout_session_id: this.checkoutSessionId,
          transaction_id: this.transactionId,
          action_type: paymentData.action_type,
          plan_id: paymentData.plan_id,
        }),
      });

      const confirmResult = await confirmResponse.json();

      if (confirmResponse.ok) {
        console.log("Payment confirmed successfully:", confirmResult);
        this.onPaymentCompleted(confirmResult);
      } else {
        throw new Error(confirmResult.error || "Payment confirmation failed");
      }
    } catch (error) {
      console.error("Payment confirmation failed:", error);
      throw error;
    }
  }

  async connectWebSocket() {
    // WebSocket connection implementation
    this.websocket = new CheckoutWebSocket(this.checkoutSessionId);
    await this.websocket.connect();
  }

  delay(ms) {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  onPaymentCompleted(result) {
    // Handle successful payment completion
    console.log("Payment completed:", result);
    // Update UI, redirect, etc.
  }
}
```

### WebSocket Connection

```javascript
class CheckoutWebSocket {
  constructor(checkoutSessionId) {
    this.checkoutSessionId = checkoutSessionId;
    this.websocket = null;
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
  }

  async connect() {
    try {
      // Get WebSocket connection info from API
      const response = await fetch(
        `/api/v1/checkout/${this.checkoutSessionId}/websocket-info/`
      );
      const connectionInfo = await response.json();

      // Connect to WebSocket
      this.websocket = new WebSocket(connectionInfo.websocket_url);

      this.websocket.onopen = () => {
        console.log("WebSocket connected");
        this.reconnectAttempts = 0;
      };

      this.websocket.onmessage = (event) => {
        this.handleMessage(JSON.parse(event.data));
      };

      this.websocket.onclose = () => {
        console.log("WebSocket disconnected");
        this.handleReconnect();
      };

      this.websocket.onerror = (error) => {
        console.error("WebSocket error:", error);
      };
    } catch (error) {
      console.error("Failed to connect to WebSocket:", error);
    }
  }

  handleMessage(data) {
    switch (data.type) {
      case "connection_established":
        console.log("WebSocket connection established");
        break;

      case "initial_status":
        this.updateUI(data);
        break;

      case "status_update":
        this.updateUI(data);
        break;

      case "payment_status_update":
        this.handlePaymentStatusUpdate(data);
        break;

      case "checkout_completed":
        this.handleCheckoutCompleted(data);
        break;

      case "checkout_failed":
        this.handleCheckoutFailed(data);
        break;

      case "pong":
        // Handle ping/pong for connection health
        break;

      default:
        console.log("Unknown message type:", data.type);
    }
  }

  handlePaymentStatusUpdate(data) {
    const { payment_status, transaction_id, details } = data;

    switch (payment_status) {
      case "completed":
        // Payment completed, proceed to confirmation
        this.confirmPayment(transaction_id);
        break;

      case "processing":
        // Payment is being processed
        this.showProcessingMessage("Payment is being processed...");
        break;

      case "failed":
        // Payment failed
        this.showErrorMessage("Payment failed. Please try again.");
        break;

      default:
        console.log("Unknown payment status:", payment_status);
    }
  }

  handleCheckoutCompleted(data) {
    // Show success message and redirect
    this.showSuccessMessage("Payment completed successfully!");
    setTimeout(() => {
      window.location.href = "/dashboard";
    }, 2000);
  }

  handleCheckoutFailed(data) {
    // Show error message
    this.showErrorMessage(data.error_message || "Payment failed");
  }

  async confirmPayment(transactionId) {
    try {
      const response = await fetch("/api/v1/checkout/confirm-payment/", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${localStorage.getItem("token")}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          checkout_session_id: this.checkoutSessionId,
          transaction_id: transactionId,
          action_type: localStorage.getItem("action_type"),
          plan_id: localStorage.getItem("plan_id"),
        }),
      });

      const result = await response.json();

      if (result.subscription_id) {
        this.handleCheckoutCompleted(result);
      } else {
        this.showErrorMessage("Payment confirmation failed");
      }
    } catch (error) {
      console.error("Payment confirmation failed:", error);
      this.showErrorMessage("Payment confirmation failed");
    }
  }

  handleReconnect() {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++;
      console.log(
        `Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts})`
      );

      setTimeout(() => {
        this.connect();
      }, 1000 * this.reconnectAttempts); // Exponential backoff
    } else {
      console.error("Max reconnection attempts reached");
      this.showErrorMessage("Connection lost. Please refresh the page.");
    }
  }

  disconnect() {
    if (this.websocket) {
      this.websocket.close();
    }
  }

  // UI update methods
  updateUI(data) {
    // Update UI based on status
    const statusElement = document.getElementById("payment-status");
    if (statusElement) {
      statusElement.textContent = data.status;
    }
  }

  showProcessingMessage(message) {
    // Show processing message
    const messageElement = document.getElementById("processing-message");
    if (messageElement) {
      messageElement.textContent = message;
      messageElement.style.display = "block";
    }
  }

  showSuccessMessage(message) {
    // Show success message
    alert(message); // Replace with better UI
  }

  showErrorMessage(message) {
    // Show error message
    alert(message); // Replace with better UI
  }
}
```

### Usage Examples

#### Basic WebSocket Usage

```javascript
// Initialize WebSocket for checkout
async function initializeCheckout(checkoutSessionId) {
  const ws = new CheckoutWebSocket(checkoutSessionId);
  await ws.connect();

  // Store reference for cleanup
  window.checkoutWebSocket = ws;
}

// Cleanup on page unload
window.addEventListener("beforeunload", () => {
  if (window.checkoutWebSocket) {
    window.checkoutWebSocket.disconnect();
  }
});
```

#### Enhanced Payment Flow Usage

```javascript
// Complete payment flow with manual status checking
async function handleSubscriptionUpgrade(planId, paymentMethod) {
  try {
    // 1. Create checkout session
    const sessionResponse = await fetch("/api/v1/checkout/create-session/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action_type: "upgrade",
        plan_id: planId,
        payment_method: paymentMethod,
      }),
    });

    const sessionResult = await sessionResponse.json();

    if (sessionResult.status === "success") {
      // 2. Initialize enhanced checkout flow
      const checkoutFlow = new EnhancedCheckoutFlow(
        sessionResult.data.checkout_session_id
      );

      // 3. Process payment with automatic status checking
      await checkoutFlow.processPayment({
        checkout_session_id: sessionResult.data.checkout_session_id,
        payment_method: paymentMethod,
        amount: sessionResult.data.amount,
        currency: sessionResult.data.currency,
      });

      console.log("Payment completed successfully!");
    }
  } catch (error) {
    console.error("Payment failed:", error);
    // Handle error (show user-friendly message, retry option, etc.)
  }
}

// Manual status check (for debugging or admin use)
async function checkPaymentStatus(checkoutSessionId, transactionId) {
  try {
    const response = await fetch("/api/v1/checkout/check-payment-status/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        checkout_session_id: checkoutSessionId,
        transaction_id: transactionId,
      }),
    });

    const result = await response.json();
    console.log("Payment status:", result);
    return result;
  } catch (error) {
    console.error("Status check failed:", error);
    throw error;
  }
}

// Manual payment confirmation (for admin use)
async function manuallyConfirmPayment(
  checkoutSessionId,
  transactionId,
  actionType,
  planId
) {
  try {
    const response = await fetch("/api/v1/checkout/confirm-payment/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        checkout_session_id: checkoutSessionId,
        transaction_id: transactionId,
        action_type: actionType,
        plan_id: planId,
      }),
    });

    const result = await response.json();
    console.log("Payment confirmed:", result);
    return result;
  } catch (error) {
    console.error("Payment confirmation failed:", error);
    throw error;
  }
}
```

## API Endpoints

### Get WebSocket Connection Information

**Endpoint**: `GET /api/v1/checkout/{checkout_session_id}/websocket-info/`

**Purpose**: Provides frontend clients with WebSocket connection details.

**Response**:

```json
{
  "websocket_url": "ws://localhost:8001/ws/checkout/cs_test_123456789/",
  "checkout_session_id": "cs_test_123456789",
  "status": "pending",
  "expires_at": "2024-01-15T10:30:00Z"
}
```

### Manual Payment Status Check

**Endpoint**: `POST /api/v1/checkout/check-payment-status/`

**Purpose**: Manually check payment status with payment gateway when webhooks fail or are delayed.

**Request**:

```json
{
  "checkout_session_id": "cs_test_123456789",
  "transaction_id": 123 // Optional if stored in session metadata
}
```

**Response (Success)**:

```json
{
  "status": "success",
  "payment_status": "completed",
  "transaction_id": 123,
  "checkout_session_id": "cs_test_123456789",
  "payment_method": "mpesa",
  "amount": "29.99",
  "currency": "USD",
  "message": "Payment completed successfully. Status: completed",
  "microservice_response": {
    "data": {
      "status": "completed",
      "transaction_id": 123,
      "amount": "29.99"
    }
  }
}
```

**Response (Pending)**:

```json
{
  "status": "pending",
  "payment_status": "processing",
  "transaction_id": 123,
  "checkout_session_id": "cs_test_123456789",
  "payment_method": "mpesa",
  "amount": "29.99",
  "currency": "USD",
  "message": "Payment is still processing. Status: processing",
  "microservice_response": {
    "data": {
      "status": "processing",
      "transaction_id": 123
    }
  }
}
```

### Confirm Payment (Updated)

**Endpoint**: `POST /api/v1/checkout/confirm-payment/`

**Purpose**: Final verification and subscription update. This endpoint now serves as a "manual webhook" that:

- Verifies payment status with payment gateway
- Updates subscription (upgrade/renewal) if payment is confirmed
- Completes the checkout process

**Request**:

```json
{
  "checkout_session_id": "cs_test_123456789",
  "transaction_id": 123,
  "action_type": "upgrade",
  "plan_id": "uuid-of-plan"
}
```

**Response**:

```json
{
  "subscription_id": "uuid",
  "action_type": "upgrade",
  "plan_name": "Professional Plan",
  "status": "active",
  "next_billing_date": "2024-02-15T10:00:00Z",
  "amount_paid": "29.99",
  "currency": "USD",
  "invoice_number": "INV-UPGRADE-12345678-20240115100000",
  "message": "Subscription upgraded successfully"
}
```

## Error Handling

### WebSocket Connection Errors

- **Connection Failed**: Automatic reconnection with exponential backoff
- **Authentication Errors**: Redirect to login
- **Session Expired**: Show error message and redirect to checkout

### Payment Status Errors

- **Payment Failed**: Show error message with retry option
- **Gateway Errors**: Show specific error message from payment gateway
- **Network Errors**: Retry mechanism with user notification

### Manual Status Check Errors

- **Transaction Not Found**: Check if transaction ID is correct or stored in session
- **Microservice Unavailable**: Retry with exponential backoff
- **Payment Still Pending**: Continue polling or show user-friendly message

### Payment Confirmation Errors

- **Validation Errors**: Check request parameters and session status
- **Payment Not Completed**: Verify payment status before confirmation
- **Subscription Update Failed**: Handle gracefully and provide retry option

## Best Practices

### Frontend Implementation

1. **Always Use Enhanced Flow**: Use `EnhancedCheckoutFlow` for better reliability
2. **Implement Retry Logic**: Add exponential backoff for status checks
3. **Show User Feedback**: Display clear status messages during payment process
4. **Handle Edge Cases**: Plan for webhook failures and manual intervention
5. **Store Transaction IDs**: Keep transaction IDs for manual status checks

### Error Recovery

1. **Webhook Failures**: Use manual status checking as fallback
2. **Network Issues**: Implement retry mechanisms with user notification
3. **Payment Gateway Issues**: Provide clear error messages and alternative options
4. **Session Expiry**: Handle gracefully with session renewal options

### Monitoring and Debugging

1. **Log Payment Events**: Track all payment-related activities
2. **Monitor Webhook Delivery**: Set up alerts for webhook failures
3. **Track Manual Interventions**: Log when manual status checks are used
4. **Performance Metrics**: Monitor response times for status checks

## Security Considerations

### Authentication

- WebSocket connections should be authenticated
- Session validation on connection
- Proper error handling for unauthorized access

### Rate Limiting

- Implement rate limiting for WebSocket connections
- Prevent abuse of WebSocket endpoints

### Data Validation

- Validate all incoming WebSocket messages
- Sanitize data before processing
- Log suspicious activities

## Testing

### WebSocket Testing

```python
# test_websocket.py
import asyncio
import websockets
import json

async def test_websocket_connection(checkout_session_id):
    uri = f"ws://localhost:8001/ws/checkout/{checkout_session_id}/"

    async with websockets.connect(uri) as websocket:
        # Test connection
        message = await websocket.recv()
        data = json.loads(message)
        assert data['type'] == 'connection_established'

        # Test ping/pong
        await websocket.send(json.dumps({'type': 'ping'}))
        pong = await websocket.recv()
        data = json.loads(pong)
        assert data['type'] == 'pong'

        # Test status request
        await websocket.send(json.dumps({'type': 'get_status'}))
        status = await websocket.recv()
        data = json.loads(status)
        assert 'status' in data

# Run test
asyncio.run(test_websocket_connection('cs_test_123456789'))
```

## Deployment Considerations

### Production Setup

1. **Redis Configuration**: Ensure Redis is properly configured for channel layers
2. **ASGI Server**: Use uvicorn or daphne for WebSocket support
3. **Load Balancing**: Configure load balancer for WebSocket connections
4. **Monitoring**: Monitor WebSocket connections and performance

### Docker Configuration

```yaml
# docker-compose.yml
services:
  web:
    build: .
    command: uvicorn backend.asgi:application --host 0.0.0.0 --port 8001 --workers 1 --ws websockets
    ports:
      - "8001:8001"
    depends_on:
      - redis

  redis:
    image: redis:alpine
    ports:
      - "6379:6379"
```

## Troubleshooting

### Common Issues

1. **WebSocket Connection Failed**

   - Check ASGI server configuration
   - Verify Redis connection
   - Check firewall settings

2. **Messages Not Received**

   - Verify room group names
   - Check channel layer configuration
   - Review message routing

3. **Performance Issues**
   - Monitor Redis performance
   - Check WebSocket connection limits
   - Review message frequency

### Debugging

Enable debug logging for WebSocket operations:

```python
# settings.py
LOGGING = {
    'loggers': {
        'core.websocket_auth': {
            'handlers': ['console', 'file'],
            'level': 'DEBUG',
        },
    },
}
```

## Conclusion

The WebSocket implementation provides real-time communication for the checkout process, enhancing user experience and reducing the need for polling. The integration with the payment gateway ensures accurate and timely status updates throughout the payment process.

The implementation is production-ready with proper error handling, reconnection logic, and security considerations. Frontend developers can use the provided JavaScript class to easily integrate WebSocket functionality into their checkout flows.
