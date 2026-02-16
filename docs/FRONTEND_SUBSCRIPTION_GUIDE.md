# Frontend Subscription & Billing Implementation Guide

## Overview

Complete frontend implementation guide for the subscription and billing system, covering trial to upgrade to renewal with automatic invoice generation 10 days before expiry.

## 🔄 **Complete Subscription Lifecycle**

```mermaid
graph TD
    A[User Signs Up] --> B[Trial Subscription]
    B --> C{Trial Expires}
    C -->|Paid Plan| D[Upgrade to Paid Plan]
    C -->|No Payment| E[Subscription Expired]
    D --> F[Active Paid Subscription]
    F --> G[10 Days Before Expiry]
    G --> H[Renewal Invoice Generated]
    H --> I[Renewal Available]
    I --> J[User Renews]
    J --> K[Subscription Extended]
    I --> L[No Renewal]
    L --> M[Subscription Expires]
```

## 📋 **API Endpoints Reference**

### **1. Get Available Plans**

```http
GET /api/v1/subscription-plans/
```

**Response**:

```typescript
interface SubscriptionPlan {
  id: string;
  name: string;
  tier: "tier1" | "tier2" | "tier3";
  price_per_month: string;
  included_users: number;
  included_stores: number;
  extra_user_price: string;
  extra_store_price: string;
  features: Record<string, any>;
  is_active: boolean;
  description: string;
}
```

### **2. Get Current Subscription**

```http
GET /api/v1/tenant-subscriptions/current/
```

**Response**:

```typescript
interface CurrentSubscription {
  id: string;
  status: "active" | "trial" | "past_due" | "canceled" | "expired";
  current_period_start: string;
  current_period_end: string;
  users_limit: number;
  stores_limit: number;
  extra_users: number;
  extra_stores: number;
  next_billing_date: string | null;
  last_payment_amount: string | null;
  last_payment_date: string | null;
  plan: SubscriptionPlan;
  tenant: {
    id: string;
    name: string;
  };
}
```

### **3. Get Upgrade Options**

```http
GET /api/v1/subscription/upgrade-options/
```

**Response**:

```typescript
interface UpgradeOption {
  plan: SubscriptionPlan;
  pricing: {
    base_plan_cost: string;
    extra_users_cost: string;
    extra_stores_cost: string;
    subtotal: string;
    discount_amount: string;
    total_amount: string;
    currency: string;
    billing_cycle: "monthly" | "annual";
    usage_breakdown: {
      current_users: number;
      current_stores: number;
      included_users: number;
      included_stores: number;
      extra_users: number;
      extra_stores: number;
    };
  };
}
```

### **4. Check Renewal Status**

```http
GET /api/v1/checkout/renewal-status/
```

**Response**:

```typescript
interface RenewalStatus {
  renewal_allowed: boolean;
  reason: string;
  days_to_expiry: number;
  subscription_status: string;
  current_period_end: string;
  renewal_invoice: {
    invoice_number: string;
    amount: string;
    due_date: string;
    billing_date: string;
  } | null;
}
```

### **5. Create Checkout Session**

```http
POST /api/v1/checkout/create-session/
```

**Request**:

```typescript
interface CreateCheckoutSessionRequest {
  action_type: "upgrade" | "renewal";
  plan_id?: string; // Required for upgrade
  billing_cycle?: "monthly" | "annual";
  coupon_code?: string;
  renewal_type?: "standard" | "early";
}
```

**Response**:

```typescript
interface CheckoutSession {
  checkout_session_id: string;
  amount: string;
  currency: string;
  action_type: "upgrade" | "renewal";
  plan_name: string;
  pricing_breakdown: {
    base_plan_cost: string;
    extra_users_cost: string;
    extra_stores_cost: string;
    subtotal: string;
    discount_amount: string;
    total_amount: string;
    currency: string;
    billing_cycle: string;
    usage_breakdown: {
      current_users: number;
      current_stores: number;
      included_users: number;
      included_stores: number;
      extra_users: number;
      extra_stores: number;
    };
  };
  invoice_preview: {
    invoice_number: string;
    billing_date: string;
    due_date: string;
    line_items: Array<{
      description: string;
      quantity: number;
      unit_price: string;
      total: string;
      type: string;
    }>;
    summary: {
      subtotal: string;
      discount: string;
      tax: string;
      total: string;
    };
  };
  expires_at: string;
}
```

### **6. Confirm Payment**

```http
POST /api/v1/checkout/confirm-payment/
```

**Request**:

```typescript
interface ConfirmPaymentRequest {
  checkout_session_id: string;
  payment_intent_id: string;
  payment_method: string;
  transaction_reference?: string;
}
```

**Response**:

```typescript
interface ConfirmPaymentResponse {
  subscription_id: string;
  action_type: "upgrade" | "renewal";
  plan_name: string;
  status: string;
  next_billing_date: string;
  amount_paid: string;
  currency: string;
  invoice_number: string;
  message: string;
}
```

### **7. Get Payment History**

```http
GET /api/v1/subscription-payments/history/
```

**Response**:

```typescript
interface PaymentHistory {
  id: string;
  amount: string;
  currency: string;
  status: "pending" | "completed" | "failed" | "refunded";
  payment_method: string;
  external_reference: string;
  paid_at: string;
  created_at: string;
  notes: string;
  invoice_number?: string;
}
```

### **8. Cancel Subscription**

```http
POST /api/v1/subscription/cancel/
```

**Request**:

```typescript
interface CancelSubscriptionRequest {
  reason?: string;
  immediate?: boolean;
}
```

**Response**:

```typescript
interface CancelSubscriptionResponse {
  subscription_id: string;
  status: string;
  cancel_at_period_end: boolean;
  canceled_at: string;
  message: string;
}
```

## 🔄 **Implementation Flows**

### **1. Trial to Paid Plan Upgrade Flow**

```typescript
const handleTrialUpgrade = async (planId: string, billingCycle: string) => {
  try {
    // 1. Show upgrade options
    const upgradeOptions = await fetchUpgradeOptions();

    // 2. Create checkout session
    const checkoutSession = await createCheckoutSession({
      action_type: "upgrade",
      plan_id: planId,
      billing_cycle: billingCycle,
    });

    // 3. Process payment
    const paymentResult = await processPaymentWithGateway(checkoutSession);

    // 4. Confirm payment
    const confirmation = await confirmPayment({
      checkout_session_id: checkoutSession.checkout_session_id,
      payment_intent_id: paymentResult.payment_intent_id,
      payment_method: paymentResult.payment_method,
    });

    // 5. Show success message
    showSuccessMessage(`Successfully upgraded to ${confirmation.plan_name}`);

    // 6. Refresh subscription data
    await refreshSubscriptionData();
  } catch (error) {
    console.error("Upgrade failed:", error);
    showErrorMessage(error.message);
  }
};
```

### **2. Renewal Flow**

```typescript
const handleRenewal = async (billingCycle: string) => {
  try {
    // 1. Check if renewal is available
    const renewalStatus = await checkRenewalStatus();

    if (!renewalStatus.renewal_allowed) {
      showWarningMessage(renewalStatus.reason);
      return;
    }

    // 2. Create renewal checkout session
    const checkoutSession = await createCheckoutSession({
      action_type: "renewal",
      billing_cycle: billingCycle,
    });

    // 3. Process payment
    const paymentResult = await processPaymentWithGateway(checkoutSession);

    // 4. Confirm payment
    const confirmation = await confirmPayment({
      checkout_session_id: checkoutSession.checkout_session_id,
      payment_intent_id: paymentResult.payment_intent_id,
      payment_method: paymentResult.payment_method,
    });

    // 5. Show success message
    showSuccessMessage(
      `Successfully renewed subscription. Next billing: ${confirmation.next_billing_date}`
    );

    // 6. Refresh subscription data
    await refreshSubscriptionData();
  } catch (error) {
    console.error("Renewal failed:", error);
    showErrorMessage(error.message);
  }
};
```

### **3. Subscription Status Monitoring**

```typescript
const monitorSubscriptionStatus = async () => {
  try {
    const subscription = await fetchCurrentSubscription();

    // Check if trial is expiring soon
    if (subscription.subscription.status === "trial") {
      const daysToExpiry = calculateDaysToExpiry(
        subscription.subscription.current_period_end
      );
      if (daysToExpiry <= 7) {
        showTrialExpiryWarning(daysToExpiry);
      }
    }

    // Check if paid subscription is expiring soon
    if (subscription.subscription.status === "active") {
      const renewalStatus = await checkRenewalStatus();
      if (renewalStatus.renewal_allowed) {
        showRenewalAvailable(renewalStatus);
      } else if (renewalStatus.days_to_expiry <= 10) {
        showRenewalReminder(renewalStatus.days_to_expiry);
      }
    }

    return subscription;
  } catch (error) {
    console.error("Failed to monitor subscription status:", error);
    throw error;
  }
};
```

## 🎨 **UI Components**

### **1. Subscription Dashboard**

```typescript
const SubscriptionDashboard = ({
  subscription,
  onUpgrade,
  onRenew,
  onCancel,
}) => {
  const [renewalStatus, setRenewalStatus] = useState(null);

  useEffect(() => {
    if (subscription.subscription.status === "active") {
      checkRenewalStatus().then(setRenewalStatus);
    }
  }, [subscription]);

  const renderStatusBadge = () => {
    const status = subscription.subscription.status;
    const statusColors = {
      trial: "bg-blue-100 text-blue-800",
      active: "bg-green-100 text-green-800",
      past_due: "bg-yellow-100 text-yellow-800",
      expired: "bg-red-100 text-red-800",
      canceled: "bg-gray-100 text-gray-800",
    };

    return (
      <span
        className={`px-2 py-1 rounded-full text-sm font-medium ${statusColors[status]}`}
      >
        {status.charAt(0).toUpperCase() + status.slice(1)}
      </span>
    );
  };

  const renderRenewalSection = () => {
    if (!renewalStatus) return null;

    if (renewalStatus.renewal_allowed) {
      return (
        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
          <h3 className="text-green-800 font-medium">Renewal Available</h3>
          <p className="text-green-600 text-sm mt-1">
            Your subscription expires in {renewalStatus.days_to_expiry} days
          </p>
          <button
            onClick={onRenew}
            className="mt-2 bg-green-600 text-white px-4 py-2 rounded-md hover:bg-green-700"
          >
            Renew Now - ${renewalStatus.renewal_invoice?.amount}
          </button>
        </div>
      );
    } else {
      return (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <h3 className="text-yellow-800 font-medium">Renewal Not Available</h3>
          <p className="text-yellow-600 text-sm mt-1">{renewalStatus.reason}</p>
        </div>
      );
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6">
      <div className="bg-white rounded-lg shadow-md p-6">
        <div className="flex justify-between items-start mb-6">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Subscription</h1>
            <p className="text-gray-600 mt-1">
              {subscription.subscription.plan.name} Plan
            </p>
          </div>
          {renderStatusBadge()}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
          <div className="bg-gray-50 rounded-lg p-4">
            <h3 className="font-medium text-gray-900 mb-2">Current Period</h3>
            <p className="text-sm text-gray-600">
              {new Date(
                subscription.subscription.current_period_start
              ).toLocaleDateString()}{" "}
              -
              {new Date(
                subscription.subscription.current_period_end
              ).toLocaleDateString()}
            </p>
          </div>

          <div className="bg-gray-50 rounded-lg p-4">
            <h3 className="font-medium text-gray-900 mb-2">Usage</h3>
            <p className="text-sm text-gray-600">
              {subscription.usage.current_users} /{" "}
              {subscription.subscription.users_limit} users
            </p>
            <p className="text-sm text-gray-600">
              {subscription.usage.current_stores} /{" "}
              {subscription.subscription.stores_limit} stores
            </p>
          </div>
        </div>

        {renderRenewalSection()}

        <div className="flex gap-4 mt-6">
          {subscription.subscription.status === "trial" && (
            <button
              onClick={() => onUpgrade(subscription.subscription.plan.id)}
              className="bg-blue-600 text-white px-6 py-2 rounded-md hover:bg-blue-700"
            >
              Upgrade Plan
            </button>
          )}

          <button
            onClick={onCancel}
            className="bg-red-600 text-white px-6 py-2 rounded-md hover:bg-red-700"
          >
            Cancel Subscription
          </button>
        </div>
      </div>
    </div>
  );
};
```

### **2. Upgrade Plans Component**

```typescript
const UpgradePlans = ({
  currentSubscription,
  upgradeOptions,
  onSelectPlan,
}) => {
  const [selectedPlan, setSelectedPlan] = useState("");
  const [billingCycle, setBillingCycle] = useState("monthly");

  const handleUpgrade = () => {
    if (selectedPlan) {
      onSelectPlan(selectedPlan, billingCycle);
    }
  };

  return (
    <div className="max-w-6xl mx-auto p-6">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Choose Your Plan</h1>
        <p className="text-gray-600 mt-2">
          Upgrade from {currentSubscription.subscription.plan.name} to get more
          features
        </p>
      </div>

      <div className="flex justify-center mb-6">
        <div className="flex bg-gray-100 rounded-lg p-1">
          <button
            onClick={() => setBillingCycle("monthly")}
            className={`px-4 py-2 rounded-md text-sm font-medium ${
              billingCycle === "monthly"
                ? "bg-white text-gray-900 shadow-sm"
                : "text-gray-600 hover:text-gray-900"
            }`}
          >
            Monthly
          </button>
          <button
            onClick={() => setBillingCycle("annual")}
            className={`px-4 py-2 rounded-md text-sm font-medium ${
              billingCycle === "annual"
                ? "bg-white text-gray-900 shadow-sm"
                : "text-gray-600 hover:text-gray-900"
            }`}
          >
            Annual (Save 20%)
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {upgradeOptions.available_plans.map((option) => (
          <div
            key={option.plan.id}
            className={`border rounded-lg p-6 cursor-pointer transition-all ${
              selectedPlan === option.plan.id
                ? "border-blue-500 bg-blue-50"
                : "border-gray-200 hover:border-gray-300"
            }`}
            onClick={() => setSelectedPlan(option.plan.id)}
          >
            <div className="text-center">
              <h3 className="text-xl font-bold text-gray-900">
                {option.plan.name}
              </h3>
              <p className="text-gray-600 text-sm mt-1">
                {option.plan.description}
              </p>

              <div className="mt-4">
                <span className="text-3xl font-bold text-gray-900">
                  ${option.pricing.total_amount}
                </span>
                <span className="text-gray-600">
                  /{billingCycle === "monthly" ? "month" : "year"}
                </span>
              </div>

              <div className="mt-4 space-y-2 text-sm text-gray-600">
                <p>✓ {option.plan.included_users} users included</p>
                <p>✓ {option.plan.included_stores} stores included</p>
                {option.pricing.usage_breakdown.extra_users > 0 && (
                  <p>
                    + {option.pricing.usage_breakdown.extra_users} extra users
                  </p>
                )}
                {option.pricing.usage_breakdown.extra_stores > 0 && (
                  <p>
                    + {option.pricing.usage_breakdown.extra_stores} extra stores
                  </p>
                )}
              </div>

              {option.pricing.discount_amount !== "0.00" && (
                <div className="mt-2 text-green-600 text-sm">
                  Save ${option.pricing.discount_amount}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      <div className="text-center mt-8">
        <button
          onClick={handleUpgrade}
          disabled={!selectedPlan}
          className="bg-blue-600 text-white px-8 py-3 rounded-md hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed"
        >
          Upgrade to Selected Plan
        </button>
      </div>
    </div>
  );
};
```

## 🚨 **Error Handling**

### **1. Error Types**

```typescript
interface SubscriptionError {
  type: "validation" | "payment" | "network" | "server";
  message: string;
  code?: string;
  details?: Record<string, any>;
}

const handleSubscriptionError = (error: SubscriptionError) => {
  switch (error.type) {
    case "validation":
      showValidationError(error.message);
      break;
    case "payment":
      showPaymentError(error.message);
      break;
    case "network":
      showNetworkError(error.message);
      break;
    case "server":
      showServerError(error.message);
      break;
  }
};
```

### **2. Common Error Scenarios**

```typescript
// Early renewal attempt
if (error.message.includes("Renewal not yet available")) {
  showWarningMessage("Renewal will be available 10 days before expiry");
}

// No renewal invoice
if (error.message.includes("No renewal invoice found")) {
  showInfoMessage(
    "Renewal invoices are automatically generated. Please try again later."
  );
}

// Expired subscription
if (error.message.includes("Subscription has already expired")) {
  showErrorMessage("Your subscription has expired. Please contact support.");
}

// Inactive subscription
if (error.message.includes("Subscription is not active")) {
  showErrorMessage("Please reactivate your subscription first.");
}
```

## 📱 **Mobile Responsive Design**

### **1. Responsive Grid Layout**

```css
/* Tailwind CSS classes for responsive design */
.subscription-grid {
  @apply grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 md:gap-6;
}

.payment-form {
  @apply max-w-md mx-auto p-4 md:p-6;
}

.status-badge {
  @apply text-xs md:text-sm px-2 py-1 rounded-full;
}
```

### **2. Mobile-First Navigation**

```typescript
const MobileSubscriptionNav = () => {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <nav className="md:hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center justify-between w-full p-4 bg-white border-b"
      >
        <span className="font-medium">Subscription</span>
        <svg
          className="w-5 h-5"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M19 9l-7 7-7-7"
          />
        </svg>
      </button>

      {isOpen && (
        <div className="bg-white border-b">
          <a
            href="#overview"
            className="block px-4 py-2 text-gray-700 hover:bg-gray-100"
          >
            Overview
          </a>
          <a
            href="#billing"
            className="block px-4 py-2 text-gray-700 hover:bg-gray-100"
          >
            Billing
          </a>
          <a
            href="#usage"
            className="block px-4 py-2 text-gray-700 hover:bg-gray-100"
          >
            Usage
          </a>
        </div>
      )}
    </nav>
  );
};
```

## 🔄 **State Management**

### **1. React Context for Subscription State**

```typescript
const SubscriptionContext = createContext();

export const SubscriptionProvider = ({ children }) => {
  const [subscription, setSubscription] = useState(null);
  const [renewalStatus, setRenewalStatus] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const refreshSubscription = async () => {
    setLoading(true);
    setError(null);

    try {
      const data = await fetchCurrentSubscription();
      setSubscription(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const checkRenewalStatus = async () => {
    try {
      const status = await checkRenewalStatus();
      setRenewalStatus(status);
    } catch (err) {
      console.error("Failed to check renewal status:", err);
    }
  };

  useEffect(() => {
    refreshSubscription();
  }, []);

  useEffect(() => {
    if (subscription?.subscription.status === "active") {
      checkRenewalStatus();
    }
  }, [subscription]);

  return (
    <SubscriptionContext.Provider
      value={{
        subscription,
        renewalStatus,
        loading,
        error,
        refreshSubscription,
        checkRenewalStatus,
      }}
    >
      {children}
    </SubscriptionContext.Provider>
  );
};

export const useSubscription = () => {
  const context = useContext(SubscriptionContext);
  if (context === undefined) {
    throw new Error(
      "useSubscription must be used within a SubscriptionProvider"
    );
  }
  return context;
};
```

## 🧪 **Testing**

### **1. Unit Tests**

```typescript
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { SubscriptionDashboard } from "./SubscriptionDashboard";

describe("SubscriptionDashboard", () => {
  const mockSubscription = {
    subscription: {
      id: "1",
      status: "active",
      plan: { name: "Basic Plan", id: "plan-1" },
      current_period_end: "2024-02-01T00:00:00Z",
    },
    usage: {
      current_users: 2,
      current_stores: 1,
      user_usage_percentage: 40,
      store_usage_percentage: 50,
    },
  };

  it("renders subscription details correctly", () => {
    render(<SubscriptionDashboard subscription={mockSubscription} />);

    expect(screen.getByText("Basic Plan")).toBeInTheDocument();
    expect(screen.getByText("Active")).toBeInTheDocument();
  });

  it("shows renewal button when renewal is available", async () => {
    const mockRenewalStatus = {
      renewal_allowed: true,
      days_to_expiry: 5,
      renewal_invoice: { amount: "29.99" },
    };

    render(
      <SubscriptionDashboard
        subscription={mockSubscription}
        renewalStatus={mockRenewalStatus}
      />
    );

    expect(screen.getByText(/Renew Now/)).toBeInTheDocument();
  });
});
```

## 📊 **Analytics & Tracking**

### **1. Event Tracking**

```typescript
const trackSubscriptionEvent = (
  event: string,
  properties: Record<string, any>
) => {
  analytics.track(event, {
    ...properties,
    timestamp: new Date().toISOString(),
    user_id: getCurrentUserId(),
  });
};

// Usage examples
trackSubscriptionEvent("subscription_upgraded", {
  from_plan: "basic",
  to_plan: "pro",
  billing_cycle: "monthly",
  amount: 49.99,
});

trackSubscriptionEvent("subscription_renewed", {
  plan: "pro",
  billing_cycle: "monthly",
  amount: 49.99,
  days_before_expiry: 8,
});
```

## 🚀 **Performance Optimization**

### **1. Lazy Loading**

```typescript
const SubscriptionDashboard = lazy(() => import("./SubscriptionDashboard"));
const UpgradePlans = lazy(() => import("./UpgradePlans"));
const PaymentProcessing = lazy(() => import("./PaymentProcessing"));

const App = () => (
  <Suspense fallback={<LoadingSpinner />}>
    <Routes>
      <Route path="/subscription" element={<SubscriptionDashboard />} />
      <Route path="/upgrade" element={<UpgradePlans />} />
      <Route path="/payment" element={<PaymentProcessing />} />
    </Routes>
  </Suspense>
);
```

### **2. Caching**

```typescript
const useSubscriptionWithCache = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);

  const fetchData = useCallback(async () => {
    const cacheKey = "subscription_data";
    const cached = sessionStorage.getItem(cacheKey);

    if (cached) {
      setData(JSON.parse(cached));
      return;
    }

    setLoading(true);
    try {
      const result = await fetchCurrentSubscription();
      setData(result);
      sessionStorage.setItem(cacheKey, JSON.stringify(result));
    } finally {
      setLoading(false);
    }
  }, []);

  return { data, loading, refetch: fetchData };
};
```

This comprehensive guide provides everything needed to implement the complete subscription and billing system frontend, from trial to upgrade to renewal, with proper error handling, responsive design, and performance optimization.
