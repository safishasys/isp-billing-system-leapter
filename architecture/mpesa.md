# 📱 M-PESA Integration SOP (Daraja API)

> Layer 1: Architecture Standard Operating Procedure
> Defines how NuxBill interacts with Safaricom's M-PESA API.

---

## 1. Workflows

### 1.1 STK Push (Lipa Na M-Pesa Online)
This is the primary method for customer payments.
1.  **Initiation:** User selects Plan -> Click "Pay with M-PESA" -> Enter Phone.
2.  **Request:** NuxBill gets Access Token (OAuth) -> Sends `STK Push` request to Daraja.
3.  **Pending State:** NuxBill records the `CheckoutRequestID` in `tbl_payment_gateway` with status 'PENDING'.
4.  **User Action:** User inputs PIN on their phone.
5.  **Callback:** Safaricom sends JSON payload to `/api/v1/mpesa/callback`.
6.  **Processing:**
    - Match `CheckoutRequestID`.
    - Verification: Check `ResultCode` (0 = Success).
    - **Action:** If success, call `BillingService.recharge_customer`.
    - **Mark:** Update transaction status to 'PAID'.

### 1.2 C2B (Paybill Validation) - *Future Scope*
Optional: For users manually sending money to Paybill.
- Requires registering Validation/Confirmation URLs.
- *Descoped for Sprint 6 (Focus on STK Push).*

---

## 2. Configuration (`.env`)

Required keys:
- `MPESA_CONSUMER_KEY`
- `MPESA_CONSUMER_SECRET`
- `MPESA_PASSKEY`
- `MPESA_SHORTCODE` (Paybill/Till)
- `MPESA_CALLBACK_BASE_URL` (Must be public HTTPS)

## 3. Security

- **Token Management:** Access tokens expire in 1 hour. we cache them or request fresh.
- **Callback Verification:** Identify payment by unique `CheckoutRequestID`.
- **Sanitization:** Phone numbers formatted to `2547...`.

## 4. Failure Handling

- **User Cancelled (1032):** Mark as 'CANCELLED'. User sees error.
- **Timeout:** If no callback in 2 mins, query status endpoint (optional) or let user retry.
