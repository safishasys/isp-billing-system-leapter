# 👤 Customer Portal SOP

> Layer 1: Architecture Standard Operating Procedure
> Defines the self-service interface for end-users.

---

## 1. Access Control

- **Login:** Users log in with `username` and `password` (Web Password).
- **Route:** `/customer/dashboard`
- **Security:** `@customer_required` decorator ensures only customers access this.

## 2. Dashboard Features

### 2.1 Current Subscription
- **Display:** Plan Name, Price, Expiration Date.
- **Status:** Active / Inactive / Expired.
- **Action:** "Renew Plan" button (triggers M-PESA STK Push).

### 2.2 Usage Statistics (Sprint 8 Scope)
- **Data Limit:** Show Plan's data limit (if any).
- **Time Limit:** Show Plan's time limit (if any).
- **Real-time Usage:** *Deferred to Phase 4 (Async HTMX)* due to performance cost of querying MikroTik per page load.

### 2.3 Recharge History
- **Source:** `tbl_transactions` filtered by `user_id`.
- **Columns:** Date, Plan, Amount, Invoice #, Method.

## 3. Order Flow (Self-Service)

1.  **Select Plan:** User views available plans (filtered by `is_public=1` if column exists, else all enabled plans).
2.  **Confirm:** Shows price and phone number.
3.  **Payment:** Triggers `MpesaService.initiate_stk_push`.
4.  **Wait:** Polling page (or manual refresh) checks `tbl_payment_gateway` status.
5.  **Success:** Redirect to Dashboard with active plan.

## 4. Profile Management

- **Edit:** Phone, Email, Full Name.
- **Password:** Change Web Password (bcrypt).
- **Router Password:** *Read-Only* or *Hidden* (managed by system).
