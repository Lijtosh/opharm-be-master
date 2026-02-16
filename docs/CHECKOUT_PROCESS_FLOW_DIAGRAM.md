# Checkout Process Flow Diagram

## Complete Three-Step Checkout Process with Payment Gateway, WebSocket & Webhook Integration

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                           FRONTEND CLIENT                                                  │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
                                                    │
                                                    │ 1. User initiates checkout
                                                    ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                           STEP 1: SESSION CREATION                                         │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐    POST /api/v1/checkout/create-session/    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │ ──────────────────────────────────────────► │   Backend       │    │   Database      │
│                 │                                            │                 │    │                 │
│ - action_type   │                                            │ - Validates     │    │ - Creates       │
│ - plan_id       │                                            │   request       │    │   CheckoutSession│
│ - payment_method│                                            │ - Calculates    │    │ - Generates     │
│ - billing_cycle │                                            │   pricing       │    │   session_id    │
└─────────────────┘                                            │ - Creates       │    │ - Sets expiry    │
                                                               │   session       │    └─────────────────┘
                                                               └─────────────────┘
                                                                        │
                                                                        │ Returns session details
                                                                        ▼
┌─────────────────┐    Response: {session_id, amount, currency, expires_at}    ┌─────────────────┐
│   Frontend      │ ◄───────────────────────────────────────────────────────── │   Backend       │
│                 │                                                           │                 │
│ - Stores        │                                                           │ - Returns       │
│   session_id    │                                                           │   session info  │
│ - Shows payment │                                                           │ - Provides      │
│   form          │                                                           │   WebSocket URL │
└─────────────────┘                                                           └─────────────────┘
                                                    │
                                                    │ 2. User selects payment method & enters details
                                                    ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                           STEP 2: PAYMENT PROCESSING                                        │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐    POST /api/v1/checkout/process-payment/    ┌─────────────────┐
│   Frontend      │ ──────────────────────────────────────────► │   Backend       │
│                 │                                            │                 │
│ - session_id    │                                            │ - Validates     │
│ - payment_method│                                            │   session       │
│ - payment_data  │                                            │ - Prepares      │
│   (phone, etc.) │                                            │   payment data  │
└─────────────────┘                                            └─────────────────┘
                                                                        │
                                                                        │ Calls Payment Gateway
                                                                        ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                        PAYMENT GATEWAY MICROSERVICE                                        │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐    process_payment()    ┌─────────────────┐    ┌─────────────────┐
│   Backend       │ ──────────────────────► │ Payment Gateway │    │ External        │
│                 │                        │ Microservice    │    │ Payment         │
│ - amount        │                        │                 │    │ Providers       │
│ - currency      │                        │ - Validates      │    │                 │
│ - customer_id   │                        │   payment data   │    │ - Stripe        │
│ - payment_method│                        │ - Routes to      │    │ - M-Pesa        │
│ - metadata      │                        │   provider       │    │ - Wallet        │
└─────────────────┘                        └─────────────────┘    └─────────────────┘
                                                                        │
                                                                        │ Payment processing
                                                                        ▼
┌─────────────────┐    Response: {transaction_id, status, data}    ┌─────────────────┐
│   Backend       │ ◄───────────────────────────────────────────── │ Payment Gateway │
│                 │                                                │ Microservice    │
│ - Processes     │                                                │                 │
│   response      │                                                │ - Returns       │
│ - Updates       │                                                │   transaction   │
│   session       │                                                │   details       │
│ - Triggers      │                                                │ - Provides      │
│   WebSocket     │                                                │   status        │
└─────────────────┘                                                └─────────────────┘
                                                                        │
                                                                        │ Sends webhook notification
                                                                        ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                           WEBHOOK PROCESSING                                               │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐    POST /api/v1/payment-webhooks/receive_webhook/    ┌─────────────────┐    ┌─────────────────┐
│ Payment Gateway │ ──────────────────────────────────────────────────► │   Backend       │    │   Database      │
│ Microservice    │                                                    │                 │    │                 │
│                 │                                                    │ - Verifies      │    │ - Updates       │
│ - notification_ │                                                    │   signature     │    │   CheckoutSession│
│   type          │                                                    │ - Processes     │    │ - Updates       │
│ - payment_intent│                                                    │   webhook       │    │   Subscription  │
│   _id           │                                                    │ - Updates       │    │ - Creates       │
│ - payment_data  │                                                    │   session       │    │   Payment Record│
│ - signature     │                                                    │ - Triggers      │    │ - Generates     │
└─────────────────┘                                                    │   WebSocket     │    │   Invoice       │
                                                                       │   notification  │    └─────────────────┘
                                                                       └─────────────────┘
                                                                        │
                                                                        │ Updates CheckoutSession
                                                                        ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                           WEBSOCKET NOTIFICATION                                           │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐    update_payment_status()    ┌─────────────────┐    ┌─────────────────┐
│   Backend       │ ────────────────────────────► │ CheckoutSession │    │ Channel Layer   │
│                 │                              │ Model           │    │ (Redis)         │
│ - payment_status│                              │                 │    │                 │
│ - transaction_id│                              │ - Updates       │    │ - Stores        │
│ - payment_data  │                              │   session       │    │   message       │
└─────────────────┘                              │ - Triggers      │    │ - Routes to     │
                                                 │   notification  │    │   WebSocket     │
                                                 └─────────────────┘    └─────────────────┘
                                                                        │
                                                                        │ Sends to connected clients
                                                                        ▼
┌─────────────────┐    payment_status_update    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │ ◄─────────────────────────── │ WebSocket       │    │ Channel Layer   │
│                 │                              │ Consumer        │    │ (Redis)         │
│ - Receives      │                              │                 │    │                 │
│   real-time     │                              │ - Handles       │    │ - Delivers      │
│   updates       │                              │   message       │    │   message to    │
│ - Updates UI    │                              │ - Sends to      │    │   room          │
│ - Shows status  │                              │   client        │    │                 │
└─────────────────┘                              └─────────────────┘    └─────────────────┘
                                                    │
                                                    │ 3. Payment status determines next step
                                                    ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                           STEP 3: PAYMENT CONFIRMATION                                      │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐    Automatic/Manual Confirmation    ┌─────────────────┐
│   Frontend      │ ──────────────────────────────────► │   Backend       │
│                 │                                    │                 │
│ - For completed │                                    │ - Validates     │
│   payments:     │                                    │   transaction   │
│   auto-confirm  │                                    │ - Updates       │
│ - For processing│                                    │   subscription  │
│   payments:     │                                    │ - Creates       │
│   wait for      │                                    │   payment record│
│   completion    │                                    │ - Sends         │
└─────────────────┘                                    │   completion    │
                                                       │   notification  │
                                                       └─────────────────┘
                                                                        │
                                                                        │ Final WebSocket notification
                                                                        ▼
┌─────────────────┐    checkout_completed    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │ ◄──────────────────────── │ WebSocket       │    │ Database        │
│                 │                           │ Consumer        │    │                 │
│ - Shows success │                           │                 │    │ - Updates       │
│   message       │                           │ - Sends final   │    │   subscription  │
│ - Redirects to  │                           │   notification  │    │ - Creates       │
│   dashboard     │                           │ - Closes        │    │   payment       │
│                 │                           │   connection    │    │   record        │
└─────────────────┘                           └─────────────────┘    └─────────────────┘

```

## Detailed Payment Method Flows

### M-Pesa Payment Flow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Frontend  │    │   Backend   │    │   M-Pesa    │    │   User      │    │ Payment     │    │   Backend   │
│             │    │             │    │   Gateway   │    │   Phone     │    │ Gateway     │    │             │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
       │                   │                   │                   │                   │                   │
       │ 1. Process        │                   │                   │                   │                   │
       │ Payment           │                   │                   │                   │                   │
       ├─────────────────► │                   │                   │                   │                   │
       │                   │ 2. Send to        │                   │                   │                   │
       │                   │ M-Pesa            │                   │                   │                   │
       │                   ├─────────────────► │                   │                   │                   │
       │                   │                   │ 3. Send STK Push  │                   │                   │
       │                   │                   ├─────────────────► │                   │                   │
       │                   │                   │                   │ 4. User enters    │                   │
       │                   │                   │                   │ PIN & confirms   │                   │
       │                   │                   │                   ├─────────────────► │                   │
       │                   │                   │ 5. Payment       │                   │                   │
       │                   │                   │ processed        │                   │                   │
       │                   │                   ├─────────────────► │                   │                   │
       │                   │ 6. Status update  │                   │                   │                   │
       │                   │ via WebSocket     │                   │                   │                   │
       │                   ├─────────────────► │                   │                   │                   │
       │ 7. Real-time      │                   │                   │                   │                   │
       │ status updates    │                   │                   │                   │                   │
       │ ◄─────────────────┤                   │                   │                   │                   │
       │                   │                   │ 8. Payment       │                   │                   │
       │                   │                   │ completed        │                   │                   │
       │                   │                   ├─────────────────► │                   │                   │
       │                   │                   │                   │ 9. Send webhook   │                   │
       │                   │                   │                   │ notification      │                   │
       │                   │                   │                   ├─────────────────► │                   │
       │                   │ 10. Process       │                   │                   │                   │
       │                   │ webhook           │                   │                   │                   │
       │                   ├─────────────────► │                   │                   │                   │
       │                   │ 11. Auto-confirm  │                   │                   │                   │
       │                   │ payment           │                   │                   │                   │
       │                   ├─────────────────► │                   │                   │                   │
       │                   │ 12. Final         │                   │                   │                   │
       │                   │ notification      │                   │                   │                   │
       │                   ├─────────────────► │                   │                   │                   │
       │ 13. Success       │                   │                   │                   │                   │
       │ message & redirect│                   │                   │                   │                   │
       │ ◄─────────────────┤                   │                   │                   │                   │
```

### Stripe/Card Payment Flow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Frontend  │    │   Backend   │    │   Stripe    │    │   Stripe    │    │ Payment     │    │   Backend   │
│             │    │             │    │   Gateway   │    │   Webhook   │    │ Gateway     │    │             │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
       │                   │                   │                   │                   │                   │
       │ 1. Process        │                   │                   │                   │                   │
       │ Payment           │                   │                   │                   │                   │
       ├─────────────────► │                   │                   │                   │                   │
       │                   │ 2. Send to        │                   │                   │                   │
       │                   │ Stripe            │                   │                   │                   │
       │                   ├─────────────────► │                   │                   │                   │
       │                   │                   │ 3. Process        │                   │                   │
       │                   │                   │ payment           │                   │                   │
       │                   │                   ├─────────────────► │                   │                   │
       │                   │ 4. Status update  │                   │                   │                   │
       │                   │ via WebSocket     │                   │                   │                   │
       │                   ├─────────────────► │                   │                   │                   │
       │ 5. Real-time      │                   │                   │                   │                   │
       │ status updates    │                   │                   │                   │                   │
       │ ◄─────────────────┤                   │                   │                   │                   │
       │                   │                   │ 6. Payment       │                   │                   │
       │                   │                   │ completed        │                   │                   │
       │                   │                   ├─────────────────► │                   │                   │
       │                   │                   │                   │ 7. Send webhook   │                   │
       │                   │                   │                   │ notification      │                   │
       │                   │                   │                   ├─────────────────► │                   │
       │                   │ 8. Process        │                   │                   │                   │
       │                   │ webhook           │                   │                   │                   │
       │                   ├─────────────────► │                   │                   │                   │
       │                   │ 9. Auto-confirm   │                   │                   │                   │
       │                   │ payment           │                   │                   │                   │
       │                   ├─────────────────► │                   │                   │                   │
       │                   │ 10. Final         │                   │                   │                   │
       │                   │ notification      │                   │                   │                   │
       │                   ├─────────────────► │                   │                   │                   │
       │ 11. Success       │                   │                   │                   │                   │
       │ message & redirect│                   │                   │                   │                   │
       │ ◄─────────────────┤                   │                   │                   │                   │
```

### Wallet Payment Flow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Frontend  │    │   Backend   │    │   Wallet    │    │   Backend   │
│             │    │             │    │   Gateway   │    │             │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
       │                   │                   │                   │
       │ 1. Process        │                   │                   │
       │ Payment           │                   │                   │
       ├─────────────────► │                   │                   │
       │                   │ 2. Send to        │                   │
       │                   │ Wallet            │                   │
       │                   ├─────────────────► │                   │
       │                   │                   │ 3. Instant        │
       │                   │                   │ processing        │
       │                   │                   ├─────────────────► │
       │                   │ 4. Immediate      │                   │
       │                   │ completion        │                   │
       │                   │ notification      │                   │
       │                   ├─────────────────► │                   │
       │ 5. Instant        │                   │                   │
       │ success           │                   │                   │
       │ ◄─────────────────┤                   │                   │
       │                   │ 6. Auto-confirm   │                   │
       │                   │ payment           │                   │
       │                   ├─────────────────► │                   │
       │                   │ 7. Final          │                   │
       │                   │ notification      │                   │
       │                   ├─────────────────► │                   │
       │ 8. Success        │                   │                   │
       │ message & redirect│                   │                   │
       │ ◄─────────────────┤                   │                   │
```

## Webhook Processing Flow

### Webhook Integration Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                        WEBHOOK PROCESSING ARCHITECTURE                                      │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Payment Gateway │    │   Webhook       │    │   Webhook       │    │   Checkout      │    │   Database      │
│ Microservice    │    │   Endpoint      │    │   Service       │    │   Session       │    │                 │
│                 │    │                 │    │                 │    │   Model         │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘    └─────────────────┘    └─────────────────┘
       │                        │                        │                        │                        │
       │ 1. Payment completed   │                        │                        │                        │
       ├──────────────────────► │                        │                        │                        │
       │                        │ 2. Verify signature    │                        │                        │
       │                        ├──────────────────────► │                        │                        │
       │                        │                        │ 3. Process webhook    │                        │
       │                        │                        ├──────────────────────► │                        │
       │                        │                        │                        │ 4. Update session     │
       │                        │                        │                        ├──────────────────────► │
       │                        │                        │                        │                        │ 5. Update DB
       │                        │                        │                        │                        ├─────►
       │                        │                        │                        │ 6. Trigger WebSocket  │
       │                        │                        │                        ├──────────────────────► │
       │                        │                        │ 7. Return success     │                        │
       │                        │                        ├──────────────────────► │                        │
       │                        │ 8. Return success      │                        │                        │
       │                        ├──────────────────────► │                        │                        │
       │ 9. Webhook confirmed   │                        │                        │                        │
       │ ◄─────────────────────┤                        │                        │                        │
```

### Webhook Security Flow

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Payment Gateway │    │   Webhook       │    │   Webhook       │    │   Environment   │
│ Microservice    │    │   Endpoint      │    │   Service       │    │   Variables     │
└─────────────────┘    └─────────────────┘    └─────────────────┘    └─────────────────┘
       │                        │                        │                        │
       │ 1. Send webhook with   │                        │                        │
       │    signature           │                        │                        │
       ├──────────────────────► │                        │                        │
       │                        │ 2. Extract signature   │                        │
       │                        │    from headers        │                        │
       │                        ├──────────────────────► │                        │
       │                        │                        │ 3. Get webhook key     │
       │                        │                        ├──────────────────────► │
       │                        │                        │                        │ 4. Return secret key │
       │                        │                        │ ◄─────────────────────┤
       │                        │                        │ 5. Verify signature   │
       │                        │                        │    using HMAC-SHA256  │
       │                        │                        ├──────────────────────► │
       │                        │ 6. Signature verified  │                        │
       │                        │    (or rejected)       │                        │
       │                        │ ◄─────────────────────┤                        │
```

### Webhook Message Processing

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Webhook       │    │   Webhook       │    │   Checkout      │    │   Subscription  │
│   Payload       │    │   Service       │    │   Session       │    │   & Payment     │
└─────────────────┘    └─────────────────┘    └─────────────────┘    └─────────────────┘
       │                        │                        │                        │
       │ 1. Webhook payload     │                        │                        │
       │    received            │                        │                        │
       ├──────────────────────► │                        │                        │
       │                        │ 2. Parse notification  │                        │
       │                        │    type & payment data │                        │
       │                        ├──────────────────────► │                        │
       │                        │                        │ 3. Find checkout      │
       │                        │                        │    session by payment │
       │                        │                        │    intent ID          │
       │                        │                        ├──────────────────────► │
       │                        │                        │                        │ 4. Update session   │
       │                        │                        │                        │    status & metadata │
       │                        │                        │                        ├─────────────────────►
       │                        │                        │ 5. Process based on   │                        │
       │                        │                        │    action type        │                        │
       │                        │                        ├──────────────────────► │                        │
       │                        │                        │                        │ 6. Update subscription│
       │                        │                        │                        │    & create payment  │
       │                        │                        │                        │    record            │
       │                        │                        │                        ├─────────────────────►
       │                        │ 7. Return processing   │                        │                        │
       │                        │    result              │                        │                        │
       │                        │ ◄─────────────────────┤                        │                        │
```

## WebSocket Message Flow

### Message Types and Sequence

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                        WEBSOCKET MESSAGE SEQUENCE                                          │
└─────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Frontend  │    │ WebSocket   │    │   Backend   │    │ Payment     │    │   Database  │
│             │    │ Consumer    │    │   Views     │    │ Gateway     │    │             │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
       │                   │                   │                   │                   │
       │ 1. Connect        │                   │                   │                   │
       │ WebSocket         │                   │                   │                   │
       ├─────────────────► │                   │                   │                   │
       │                   │ 2. Join room      │                   │                   │
       │                   ├─────────────────► │                   │                   │
       │                   │                   │                   │                   │
       │ 3. connection_    │                   │                   │                   │
       │ established       │                   │                   │                   │
       │ ◄─────────────────┤                   │                   │                   │
       │                   │ 4. initial_status │                   │                   │
       │                   ├─────────────────► │                   │                   │
       │ 5. initial_status │                   │                   │                   │
       │ ◄─────────────────┤                   │                   │                   │
       │                   │                   │ 6. Process        │                   │
       │                   │                   │ payment           │                   │
       │                   │                   ├─────────────────► │                   │
       │                   │                   │                   │ 7. Payment        │
       │                   │                   │                   │ processing        │
       │                   │                   │                   ├─────────────────► │
       │                   │                   │ 8. Update session │                   │
       │                   │                   ├─────────────────► │                   │
       │                   │ 9. payment_status_│                   │                   │
       │                   │ update            │                   │                   │
       │                   ├─────────────────► │                   │                   │
       │ 10. payment_      │                   │                   │                   │
       │ status_update     │                   │                   │                   │
       │ ◄─────────────────┤                   │                   │                   │
       │                   │                   │ 11. Confirm       │                   │
       │                   │                   │ payment           │                   │
       │                   │                   ├─────────────────► │                   │
       │                   │ 12. checkout_     │                   │                   │
       │                   │ completed         │                   │                   │
       │                   ├─────────────────► │                   │                   │
       │ 13. checkout_     │                   │                   │                   │
       │ completed         │                   │                   │                   │
       │ ◄─────────────────┤                   │                   │                   │
```

### Webhook Message Formats

#### Payment Completed Webhook

```json
{
  "notification_type": "subscription_payment_completed",
  "timestamp": "2024-01-15T10:30:00Z",
  "platform_id": "stripe",
  "payment_intent_id": "tx_1234567890",
  "payment": {
    "external_reference": "cs_test_123456789",
    "amount": "29.99",
    "currency": "USD",
    "status": "completed",
    "payment_method": "stripe",
    "customer_id": "tenant_550e8400",
    "metadata": {
      "checkout_session_id": "cs_test_123456789",
      "action_type": "upgrade",
      "tenant_id": "550e8400-e29b-41d4-a716-446655440002"
    }
  }
}
```

#### Payment Failed Webhook

```json
{
  "notification_type": "subscription_payment_failed",
  "timestamp": "2024-01-15T10:30:00Z",
  "platform_id": "stripe",
  "payment_intent_id": "tx_1234567890",
  "payment": {
    "external_reference": "cs_test_123456789",
    "amount": "29.99",
    "currency": "USD",
    "status": "failed",
    "payment_method": "stripe",
    "error_code": "card_declined",
    "error_message": "Your card was declined",
    "customer_id": "tenant_550e8400",
    "metadata": {
      "checkout_session_id": "cs_test_123456789",
      "action_type": "upgrade",
      "tenant_id": "550e8400-e29b-41d4-a716-446655440002"
    }
  }
}
```

#### M-Pesa Payment Webhook

```json
{
  "notification_type": "subscription_payment_completed",
  "timestamp": "2024-01-15T10:30:00Z",
  "platform_id": "mpesa",
  "payment_intent_id": "tx_1234567890",
  "payment": {
    "external_reference": "cs_test_123456789",
    "amount": "29.99",
    "currency": "KES",
    "status": "completed",
    "payment_method": "mpesa",
    "customer_id": "tenant_550e8400",
    "checkout_request_id": "ws_CO_1234567890",
    "merchant_request_id": "12345-12345678-1",
    "main_transaction_id": "TQ1234567890",
    "metadata": {
      "checkout_session_id": "cs_test_123456789",
      "action_type": "upgrade",
      "tenant_id": "550e8400-e29b-41d4-a716-446655440002"
    }
  }
}
```

### WebSocket Message Format Examples

#### Connection Established

```json
{
  "type": "connection_established",
  "checkout_session_id": "cs_test_123456789",
  "message": "WebSocket connection established"
}
```

#### Initial Status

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

#### Payment Status Update

```json
{
  "type": "payment_status_update",
  "checkout_session_id": "cs_test_123456789",
  "payment_status": "processing",
  "transaction_id": "tx_1234567890",
  "timestamp": "2024-01-15T10:30:00Z",
  "details": {
    "payment_method": "mpesa",
    "amount": "29.99",
    "currency": "USD",
    "checkout_request_id": "ws_CO_1234567890",
    "merchant_request_id": "12345-12345678-1"
  },
  "message": "Payment status updated to: processing"
}
```

#### Checkout Completed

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

## Error Handling Flow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Frontend  │    │   Backend   │    │ Payment     │    │ WebSocket   │
│             │    │             │    │ Gateway     │    │ Consumer    │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
       │                   │                   │                   │
       │ 1. Process        │                   │                   │
       │ Payment           │                   │                   │
       ├─────────────────► │                   │                   │
       │                   │ 2. Send to        │                   │
       │                   │ Gateway           │                   │
       │                   ├─────────────────► │                   │
       │                   │                   │ 3. Payment fails  │
       │                   │                   ├─────────────────► │
       │                   │ 4. Handle error   │                   │
       │                   ├─────────────────► │                   │
       │                   │ 5. checkout_failed│                   │
       │                   ├─────────────────► │                   │
       │ 6. Error message  │                   │                   │
       │ ◄─────────────────┤                   │                   │
       │                   │ 7. Retry option   │                   │
       │                   ├─────────────────► │                   │
```

## Key Integration Points

### 1. Payment Gateway Integration

- **Microservice Client**: `core.microservice_client.PaymentService`
- **Payment Processing**: `process_payment()` method
- **Response Handling**: `handle_payment_response()` method
- **Error Handling**: `PaymentGatewayError` exceptions

### 2. Webhook Integration

- **Webhook Endpoint**: `POST /api/v1/payment-webhooks/receive_webhook/`
- **Webhook Service**: `core.services.WebhookService`
- **Signature Verification**: HMAC-SHA256 with secret key
- **Security**: `WebhookKeyService` for key management
- **Processing**: Automatic session updates and WebSocket notifications

### 3. WebSocket Integration

- **Consumer**: `SubscriptionCheckoutConsumer`
- **Channel Layer**: Redis-based message routing
- **Room Management**: Session-specific rooms
- **Message Types**: Status updates, completion, failure

### 4. Database Integration

- **CheckoutSession Model**: Stores session state and payment data
- **Subscription Model**: Updated on successful payment
- **Payment Records**: Created for audit trail
- **Metadata Storage**: Payment gateway response data

### 5. Frontend Integration

- **WebSocket Connection**: Real-time status updates
- **Payment Processing**: Method-specific handling
- **UI Updates**: Status indicators and progress
- **Error Handling**: User-friendly error messages

## Benefits of This Architecture

### 1. Real-time Updates

- Instant payment status notifications
- No polling required
- Better user experience

### 2. Scalability

- Redis-based message routing
- Multiple server instance support
- Load balancer compatibility

### 3. Reliability

- Automatic reconnection
- Error handling and recovery
- Payment gateway integration

### 4. Flexibility

- Multiple payment method support
- Extensible message types
- Customizable UI updates

### 5. Security

- Session validation
- Message authentication
- Secure payment processing

This architecture provides a complete, robust, and scalable checkout process with real-time updates and seamless payment gateway integration.
