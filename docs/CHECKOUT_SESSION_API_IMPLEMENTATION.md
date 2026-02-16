# Checkout Session API Implementation

## Overview

This document provides the complete API endpoints, WebSocket integration, and implementation details for the real-time subscription checkout system. Frontend developers can use this guide to integrate the checkout flow with real-time status updates.

## 🏗️ Architecture

The checkout system consists of:

1. **REST API Endpoints** - For creating sessions and processing payments
2. **WebSocket Connections** - For real-time status updates
3. **Manual Status Checking** - Fallback mechanism for status verification

## 1. Checkout Flow Overview

```
1. Create Checkout Session → 2. Get WebSocket Info → 3. Connect WebSocket → 4. Process Payment → 5. Real-time Updates → 6. Handle Completion
```

## 2. API Endpoints

### 2.1 Create Checkout Session

**Endpoint:** `POST /api/v1/checkout/create-session/`

**Request:**

```json
{
  "action_type": "upgrade", // "upgrade" or "renewal"
  "plan_id": "550e8400-e29b-41d4-a716-446655440000", // Required for upgrades - can be UUID or plan name (e.g., "Professional", "Trial Plan")
  "billing_cycle": "monthly", // "monthly" or "annual"
  "coupon_code": "SAVE20" // Optional
}
```

**Response:**

```json
{
  "checkout_session_id": "cs_test_123456789",
  "amount": "29.99",
  "currency": "USD",
  "action_type": "upgrade",
  "plan": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "name": "Tier 2",
    "tier": "tier2",
    "price_per_month": "29.99"
  },
  "expires_at": "2024-01-15T10:30:00Z",
  "websocket_url": "ws://localhost:8001/ws/checkout/cs_test_123456789/"
}
```

### 2.2 Get WebSocket Connection Information

**Endpoint:** `GET /api/v1/checkout/{checkout_session_id}/websocket-info/`

**Response:**

```json
{
  "checkout_session_id": "cs_test_123456789",
  "websocket_url": "ws://localhost:8001/ws/checkout/cs_test_123456789/",
  "status": "pending",
  "expires_at": "2024-01-15T10:30:00Z",
  "connection_info": {
    "protocol": "ws",
    "host": "localhost:8001",
    "path": "/ws/checkout/cs_test_123456789/"
  },
  "message_types": {
    "initial_status": "Sent when client connects",
    "status_update": "Sent when status changes",
    "checkout_completed": "Sent when payment completes successfully",
    "checkout_failed": "Sent when payment fails",
    "pong": "Response to ping messages"
  },
  "example_messages": {
    "ping": { "type": "ping" },
    "get_status": { "type": "get_status" }
  }
}
```

### 2.3 Process Payment

**Endpoint:** `POST /api/v1/checkout/confirm-payment/`

**Request:**

```json
{
  "checkout_session_id": "cs_test_123456789",
  "payment_method": "card", // "card", "mpesa", "wallet"
  "payment_details": {
    "card_number": "4242424242424242",
    "expiry_month": "12",
    "expiry_year": "2025",
    "cvv": "123"
  }
}
```

**Response:**

```json
{
  "status": "processing",
  "message": "Payment is being processed",
  "payment_intent_id": "pi_test_123456",
  "checkout_session_id": "cs_test_123456789"
}
```

### 2.4 Get Checkout Session Status (Manual Fallback)

**Endpoint:** `GET /api/v1/checkout/session-details/`

**Request:**

```json
{
  "checkout_session_id": "cs_test_123456789"
}
```

**Response:**

```json
{
  "checkout_session_id": "cs_test_123456789",
  "status": "processing",
  "action_type": "upgrade",
  "amount": "29.99",
  "currency": "USD",
  "payment_intent_id": "pi_test_123456",
  "external_reference": "txn_123456",
  "expires_at": "2024-01-15T10:30:00Z",
  "created_at": "2024-01-15T10:00:00Z",
  "updated_at": "2024-01-15T10:05:00Z"
}
```

### 2.5 Health Check

**Endpoint:** `GET /api/v1/health/`

**Response:**

```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:00:00Z",
  "service": "pharmacy-backend",
  "version": "1.0.0"
}
```

### 2.6 Request Parameters

#### Plan ID Flexibility

The `plan_id` parameter in the create-session endpoint supports both UUID and plan name formats:

**UUID Format (Recommended):**

```json
{
  "plan_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Plan Name Format:**

```json
{
  "plan_id": "Professional"
}
```

**Plan Name Examples:**

- `"Trial Plan"`
- `"Professional"`
- `"Enterprise"`
- `"Basic"`

The system will first try to find the plan by UUID, and if that fails, it will search by plan name (case-insensitive).

**Error Handling:**

- Invalid plan names or UUIDs will return a 400 Bad Request with a clear error message
- Missing required fields will return appropriate validation errors
- All validation errors are returned as structured JSON responses for easy frontend handling

## 3. WebSocket Integration

### 3.1 WebSocket URL Structure

```
ws://localhost:8001/ws/checkout/{checkout_session_id}/
```

### 3.2 Connection Flow

1. **Get WebSocket Info**: Call the websocket-info endpoint
2. **Connect**: Use the provided WebSocket URL
3. **Receive Initial Status**: Get current session status
4. **Listen for Updates**: Receive real-time status changes
5. **Handle Completion**: Process success/failure events

### 3.3 WebSocket Messages

#### Incoming Messages (Client → Server)

**Ping Message:**

```json
{
  "type": "ping"
}
```

**Get Status Message:**

```json
{
  "type": "get_status"
}
```

#### Outgoing Messages (Server → Client)

**Initial Status Message:**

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

**Status Update Message:**

```json
{
  "type": "status_update",
  "checkout_session_id": "cs_test_123456789",
  "status": "processing",
  "timestamp": "2024-01-15T10:05:00Z",
  "details": {
    "payment_intent_id": "pi_test_123456",
    "external_reference": "txn_123456",
    "updated_at": "2024-01-15T10:05:00Z"
  },
  "message": "Payment is being processed"
}
```

**Checkout Completed Message:**

```json
{
  "type": "checkout_completed",
  "checkout_session_id": "cs_test_123456789",
  "subscription_id": "550e8400-e29b-41d4-a716-446655440000",
  "tenant_id": "660e8400-e29b-41d4-a716-446655440001",
  "amount": "29.99",
  "currency": "USD",
  "timestamp": "2024-01-15T10:10:00Z",
  "details": {
    "external_reference": "txn_123456",
    "payment_method": "card"
  }
}
```

**Checkout Failed Message:**

```json
{
  "type": "checkout_failed",
  "checkout_session_id": "cs_test_123456789",
  "error_code": "card_declined",
  "error_message": "Your card was declined",
  "timestamp": "2024-01-15T10:10:00Z"
}
```

**Pong Message:**

```json
{
  "type": "pong",
  "timestamp": "2024-01-15T10:00:00Z"
}
```

**Error Message:**

```json
{
  "type": "error",
  "message": "Invalid message format"
}
```

## 4. Frontend Integration Examples

### 4.1 JavaScript Implementation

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
        const data = JSON.parse(event.data);
        this.handleMessage(data);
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
      case "initial_status":
        this.updateUI(data);
        break;

      case "status_update":
        this.updateStatus(data);
        break;

      case "checkout_completed":
        this.handleCompletion(data);
        break;

      case "checkout_failed":
        this.handleFailure(data);
        break;

      case "pong":
        // Handle pong response
        break;

      case "error":
        console.error("WebSocket error:", data.message);
        break;
    }
  }

  // Manual status check fallback
  async checkStatusManually() {
    try {
      const response = await fetch("/api/v1/checkout/session-details/", {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${this.getAuthToken()}`,
        },
        body: JSON.stringify({
          checkout_session_id: this.checkoutSessionId,
        }),
      });

      if (response.ok) {
        const data = await response.json();
        this.handleStatusUpdate(data);
        return data;
      }
    } catch (error) {
      console.error("Failed to check status via API:", error);
    }
  }

  sendPing() {
    if (this.websocket && this.websocket.readyState === WebSocket.OPEN) {
      this.websocket.send(JSON.stringify({ type: "ping" }));
    }
  }

  disconnect() {
    if (this.websocket) {
      this.websocket.close();
    }
  }
}

// Usage
const checkoutWebSocket = new CheckoutWebSocket("cs_test_123456789");
checkoutWebSocket.connect();

// Send ping every 30 seconds to keep connection alive
setInterval(() => {
  checkoutWebSocket.sendPing();
}, 30000);
```

### 4.2 React Implementation

```jsx
import React, { useEffect, useState, useRef } from "react";

const CheckoutStatus = ({ checkoutSessionId }) => {
  const [status, setStatus] = useState("connecting");
  const [amount, setAmount] = useState("");
  const [currency, setCurrency] = useState("");
  const [error, setError] = useState(null);
  const [connectionType, setConnectionType] = useState("websocket");
  const websocketRef = useRef(null);

  const connectWebSocket = async () => {
    try {
      // Get connection info
      const response = await fetch(
        `/api/v1/checkout/${checkoutSessionId}/websocket-info/`
      );
      const connectionInfo = await response.json();

      // Connect to WebSocket
      const ws = new WebSocket(connectionInfo.websocket_url);
      websocketRef.current = ws;

      ws.onopen = () => {
        setStatus("connected");
        setConnectionType("websocket");
      };

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        handleMessage(data);
      };

      ws.onclose = () => {
        setStatus("disconnected");
        // Fallback to manual polling
        startPolling();
      };

      ws.onerror = () => {
        setError("WebSocket connection error");
        startPolling();
      };
    } catch (error) {
      setError("Failed to connect to WebSocket");
      startPolling();
    }
  };

  const startPolling = () => {
    setConnectionType("polling");
    // Poll every 3 seconds
    const interval = setInterval(checkStatusManually, 3000);
    return () => clearInterval(interval);
  };

  const checkStatusManually = async () => {
    try {
      const response = await fetch("/api/v1/checkout/session-details/", {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${getAuthToken()}`,
        },
        body: JSON.stringify({
          checkout_session_id: checkoutSessionId,
        }),
      });

      if (response.ok) {
        const data = await response.json();
        setStatus(data.status);
        setAmount(data.amount);
        setCurrency(data.currency);
      }
    } catch (error) {
      console.error("Manual status check failed:", error);
    }
  };

  const handleMessage = (data) => {
    switch (data.type) {
      case "initial_status":
        setStatus(data.status);
        setAmount(data.amount);
        setCurrency(data.currency);
        break;

      case "status_update":
        setStatus(data.status);
        break;

      case "checkout_completed":
        setStatus("completed");
        // Handle completion
        break;

      case "checkout_failed":
        setStatus("failed");
        setError(data.error_message);
        break;
    }
  };

  useEffect(() => {
    connectWebSocket();

    return () => {
      if (websocketRef.current) {
        websocketRef.current.close();
      }
    };
  }, [checkoutSessionId]);

  return (
    <div className="checkout-status">
      <h3>Payment Status</h3>
      <div className={`status-indicator ${status}`}>{status.toUpperCase()}</div>
      <div className="connection-type">
        {connectionType === "websocket" ? "Real-time" : "Polling"}
      </div>
      {amount && (
        <div className="amount">
          {amount} {currency}
        </div>
      )}
      {error && <div className="error">{error}</div>}
    </div>
  );
};

export default CheckoutStatus;
```

## 5. Complete Checkout Flow

### 5.1 Step-by-Step Implementation

1. **Create Checkout Session**

   ```javascript
   const response = await fetch("/api/v1/checkout/create-session/", {
     method: "POST",
     headers: {
       "Content-Type": "application/json",
       Authorization: `Bearer ${token}`,
     },
     body: JSON.stringify({
       action_type: "upgrade",
       plan_id: "550e8400-e29b-41d4-a716-446655440000",
       billing_cycle: "monthly",
     }),
   });
   const session = await response.json();
   ```

2. **Connect to WebSocket**

   ```javascript
   const checkoutWebSocket = new CheckoutWebSocket(session.checkout_session_id);
   await checkoutWebSocket.connect();
   ```

3. **Process Payment**

   ```javascript
   const paymentResponse = await fetch("/api/v1/checkout/confirm-payment/", {
     method: "POST",
     headers: {
       "Content-Type": "application/json",
       Authorization: `Bearer ${token}`,
     },
     body: JSON.stringify({
       checkout_session_id: session.checkout_session_id,
       payment_method: "card",
       payment_details: {
         card_number: "4242424242424242",
         expiry_month: "12",
         expiry_year: "2025",
         cvv: "123",
       },
     }),
   });
   ```

4. **Handle Real-time Updates**

   ```javascript
   checkoutWebSocket.onComplete = (subscriptionId) => {
     console.log("Payment completed!", subscriptionId);
     // Redirect to success page
   };

   checkoutWebSocket.onError = (error) => {
     console.error("Payment failed:", error);
     // Show error message
   };
   ```

### 5.2 Status Flow

```
pending → processing → completed/failed
```

- **pending**: Session created, waiting for payment
- **processing**: Payment being processed
- **completed**: Payment successful, subscription updated
- **failed**: Payment failed, can retry
- **expired**: Session expired, need new session

## 6. Error Handling

### 6.1 WebSocket Connection Errors

- **Missing checkout_session_id**: Connection rejected
- **Invalid checkout session**: Connection rejected
- **Expired checkout session**: Connection rejected

### 6.2 Payment Errors

- **Card declined**: Payment failed, show error message
- **Insufficient funds**: Payment failed, suggest alternative
- **Network error**: Retry payment or use manual status check

### 6.3 Fallback Mechanisms

1. **Automatic reconnection**: WebSocket reconnects on failure
2. **Manual status checking**: REST API endpoint for status verification
3. **Polling fallback**: Automatic polling when WebSocket unavailable

## 7. Testing

### 7.1 Test WebSocket Connection

```javascript
// Test WebSocket connection
const ws = new WebSocket("ws://localhost:8001/ws/checkout/cs_test_123456789/");

ws.onopen = () => {
  console.log("Connected");
  ws.send(JSON.stringify({ type: "ping" }));
};

ws.onmessage = (event) => {
  console.log("Received:", JSON.parse(event.data));
};
```

### 7.2 Test API Endpoints

```bash
# Test health check
curl http://localhost:8001/api/v1/health/

# Test checkout session creation
curl -X POST http://localhost:8001/api/v1/checkout/create-session/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_token" \
  -d '{"action_type":"upgrade","plan_id":"plan_uuid"}'
```

## 8. Best Practices

### 8.1 WebSocket Management

- Always handle connection failures gracefully
- Implement automatic reconnection with exponential backoff
- Send ping messages to keep connections alive
- Clean up connections on component unmount

### 8.2 Error Handling

- Provide fallback mechanisms for WebSocket failures
- Show clear error messages to users
- Allow retry for failed payments
- Log errors for debugging

### 8.3 User Experience

- Show real-time status updates
- Provide clear progress indicators
- Handle edge cases (expired sessions, network issues)
- Give users control over retry attempts

## 9. Security Considerations

- WebSocket connections validate session existence and expiration
- Users can only connect to their own checkout sessions
- All API endpoints require authentication
- WebSocket messages are validated for proper format

This implementation provides a robust, real-time checkout experience with comprehensive error handling and fallback mechanisms.
