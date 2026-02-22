# 🔔 Notification System SOP

> Layer 1: Architecture Standard Operating Procedure
> Defines how NuxBill sends alerts via Email, SMS, WhatsApp, and Telegram.

---

## 1. Unified Dispatcher

The `NotificationService` acts as a central hub.
- **Input:** `send_message(customer_id, message, channels=['sms', 'email'])`
- **Logic:**
  1.  Fetch Customer preferences (if any).
  2.  Resolve Contact Info (Phone, Email, Telegram Chat ID).
  3.  Dispatch to specific drivers.
  4.  Log result in `tbl_message_logs`.

## 2. SMS Integration

We support a **Driver-based** approach.

### 2.1 Africa's Talking (Default)
- **Env Vars:** `SMS_PROVIDER=africastalking`, `AT_USERNAME`, `AT_API_KEY`.
- **Sender ID:** Optional (Alphanumeric).

### 2.2 Generic HTTP (For Movetech, Celcom, etc.)
- **Env Vars:** `SMS_PROVIDER=generic`
- **Config:** `SMS_GENERIC_URL`, `SMS_GENERIC_PAYLOAD` (template with `{phone}`, `{message}`).

## 3. WhatsApp Integration (Meta Cloud API)

- **Official API** is preferred for stability.
- **Env Vars:** `WHATSAPP_PROVIDER=meta`, `META_PHONE_ID`, `META_ACCESS_TOKEN`.
- **Templates:** Marketing/Utility templates must be pre-approved.
- **Session Messages:** Free-form text allowed *only* if user messaged us in last 24h.
- **Fallback:** If WhatsApp fails (outside 24h window), fallback to SMS.

## 4. Telegram Integration

- **Bot API:** Simple HTTP Post.
- **Mapping:** Customers must "Start" the bot to link their account (via `/start <customer_id>` or phone match).
- *Currently:* We treat Telegram as an Admin/Agent channel, or mapped manually in `tbl_customers` (custom field).

## 5. Privacy & Limits

- **Rate Limiting:** Prevent spamming users (e.g. max 1 SMS per minute per user).
- **Time Check:** Avoid sending marketing SMS at night (8 PM - 7 AM). Transactional (Billing) allowed 24/7.
