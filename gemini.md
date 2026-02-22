# 📜 Project Constitution — gemini.md

> This file is **LAW**. All schemas, rules, and architectural invariants are defined here.
> Only update when: a schema changes, a rule is added, or architecture is modified.

---

## 1. Project Identity

- **Project Name:** NuxBill (Hardened Flask Billing System)
- **North Star:** Complete, security-hardened Flask replacement of phpnuxbill — same capabilities, zero PHP dependency, zero backdoor risk.
- **Created:** 2026-02-11
- **Status:** 🏗️ Phase 1 — Blueprint (Approved)
- **Stack:** Python 3.12+ / Flask / MySQL (MariaDB) / Jinja2 / SQLAlchemy

---

## 2. Security Mandate (NON-NEGOTIABLE)

This project exists because of security concerns. These rules override ALL other considerations:

| # | Rule | Implementation |
|---|------|---------------|
| S1 | **No PHP code** | Entire system is Python/Flask |
| S2 | **bcrypt passwords** | All passwords hashed with bcrypt (cost=12). SHA1 migration on first login |
| S3 | **CSRF protection** | Flask-WTF CSRF on all forms |
| S4 | **SQL injection prevention** | SQLAlchemy ORM only — no raw SQL except migrations |
| S5 | **Rate limiting** | Flask-Limiter on all auth endpoints (5/min login, 20/min API) |
| S6 | **Session security** | Secure, HttpOnly, SameSite cookies. Server-side sessions |
| S7 | **Input validation** | marshmallow/WTForms on all inputs. Whitelist, never blacklist |
| S8 | **Audit logging** | Every admin/agent action logged to `tbl_logs` with IP, user, action, timestamp |
| S9 | **Role-based access** | Decorator-enforced. No role check = no access |
| S10 | **Secrets management** | All secrets in `.env`, loaded via python-dotenv. Never committed |
| S11 | **XSS prevention** | Jinja2 autoescaping ON. `|safe` filter banned except for pre-sanitized content |
| S12 | **API authentication** | JWT tokens with expiration for API routes. HMAC-signed |
| S13 | **MikroTik credentials encrypted** | Router passwords encrypted at rest (Fernet symmetric) |

---

## 3. Data Schema

### 3.1 Database: MySQL/MariaDB (backward-compatible with phpnuxbill)

The Flask system reads/writes the **same database** as phpnuxbill. Tables are enhanced but backward-compatible.

#### Core Entity Schemas (JSON representation for Flask/API)

**Customer (tbl_customers)**
```json
{
  "id": "int",
  "username": "string(45)",
  "password": "string(255) — bcrypt hash",
  "fullname": "string(45)",
  "email": "string(128)",
  "phonenumber": "string(20)",
  "address": "string",
  "city": "string(255)",
  "district": "string(255)",
  "state": "string(255)",
  "zip": "string(10)",
  "coordinates": "string(50)",
  "account_type": "enum(Business, Personal)",
  "balance": "decimal(15,2)",
  "service_type": "enum(Hotspot, PPPoE, Others)",
  "auto_renewal": "boolean",
  "status": "enum(Active, Banned, Disabled, Inactive, Limited, Suspended)",
  "pppoe_username": "string(32)",
  "pppoe_password": "string(45)",
  "pppoe_ip": "string(32)",
  "photo": "string(128)",
  "created_by": "int (FK → tbl_users)",
  "created_at": "datetime",
  "last_login": "datetime"
}
```

**Plan (tbl_plans)**
```json
{
  "id": "int",
  "name_plan": "string(40)",
  "id_bw": "int (FK → tbl_bandwidth)",
  "price": "decimal (stored varchar(40), cast on read)",
  "price_old": "string(40)",
  "type": "enum(Hotspot, PPPOE, Balance)",
  "typebp": "enum(Unlimited, Limited)",
  "limit_type": "enum(Time_Limit, Data_Limit, Both_Limit) nullable",
  "time_limit": "int unsigned nullable",
  "time_unit": "enum(Mins, Hrs) nullable",
  "data_limit": "int unsigned nullable",
  "data_unit": "enum(MB, GB) nullable",
  "validity": "int",
  "validity_unit": "enum(Mins, Hrs, Days, Months, Period)",
  "shared_users": "int nullable",
  "routers": "string(32)",
  "is_radius": "boolean",
  "pool": "string(40) nullable",
  "plan_expired": "int",
  "expired_date": "int",
  "enabled": "boolean",
  "prepaid": "enum(yes, no)",
  "plan_type": "enum(Business, Personal)",
  "device": "string(32)",
  "on_login": "text nullable",
  "on_logout": "text nullable"
}
```

**Transaction (tbl_transactions)**
```json
{
  "id": "int",
  "invoice": "string(25)",
  "username": "string(32)",
  "user_id": "int",
  "plan_name": "string(40)",
  "price": "string(40)",
  "recharged_on": "date",
  "recharged_time": "time",
  "expiration": "date",
  "time": "time",
  "method": "string(128)",
  "routers": "string(32)",
  "type": "enum(Hotspot, PPPOE, Balance)",
  "note": "string(256)",
  "admin_id": "int"
}
```

**User Recharge / Active Subscription (tbl_user_recharges)**
```json
{
  "id": "int",
  "customer_id": "int (FK → tbl_customers)",
  "username": "string(32)",
  "plan_id": "int (FK → tbl_plans)",
  "namebp": "string(40)",
  "recharged_on": "date",
  "recharged_time": "time",
  "expiration": "date",
  "time": "time",
  "status": "string(20) — 'on'/'off'",
  "method": "string(128)",
  "routers": "string(32)",
  "type": "string(15)",
  "admin_id": "int"
}
```

**Router (tbl_routers)**
```json
{
  "id": "int",
  "name": "string(32)",
  "ip_address": "string(128)",
  "username": "string(50)",
  "password": "string(60) — Fernet encrypted at rest",
  "description": "string(256)",
  "coordinates": "string(50)",
  "status": "enum(Online, Offline)",
  "last_seen": "datetime",
  "coverage": "string(8)",
  "enabled": "boolean"
}
```

**Payment Gateway Transaction (tbl_payment_gateway)**
```json
{
  "id": "int",
  "username": "string(32)",
  "user_id": "int",
  "gateway": "string(32)",
  "gateway_trx_id": "string(512)",
  "plan_id": "int",
  "plan_name": "string(40)",
  "routers_id": "int",
  "routers": "string(32)",
  "price": "string(40)",
  "pg_url_payment": "string(512)",
  "payment_method": "string(32)",
  "payment_channel": "string(32)",
  "pg_request": "text",
  "pg_paid_response": "text",
  "expired_date": "datetime",
  "created_date": "datetime",
  "paid_date": "datetime",
  "trx_invoice": "string(25)",
  "status": "int — 1=unpaid, 2=paid, 3=failed, 4=canceled"
}
```

**Voucher (tbl_voucher)**
```json
{
  "id": "int",
  "type": "enum(Hotspot, PPPOE)",
  "routers": "string(32)",
  "id_plan": "int (FK → tbl_plans)",
  "code": "string(55)",
  "user": "string(45)",
  "status": "string(25) — unused/used",
  "created_at": "datetime",
  "used_date": "datetime nullable",
  "generated_by": "int"
}
```

**Admin/Staff User (tbl_users)**
```json
{
  "id": "int",
  "root": "int — sub-account parent",
  "username": "string(45)",
  "fullname": "string(45)",
  "password": "string(255) — bcrypt",
  "phone": "string(32)",
  "email": "string(128)",
  "city": "string(64)",
  "user_type": "enum(SuperAdmin, Admin, Report, Agent, Sales)",
  "status": "enum(Active, Inactive)",
  "photo": "string(128)",
  "last_login": "datetime",
  "login_token": "string(40)",
  "creationdate": "datetime"
}
```

### 3.2 API Response Envelope

All API responses follow this structure:
```json
{
  "status": "success | error",
  "message": "Human-readable message",
  "data": {},
  "meta": {
    "page": 1,
    "per_page": 20,
    "total": 100,
    "timestamp": "ISO8601"
  }
}
```

---

## 4. Behavioral Rules

| # | Rule | Description |
|---|------|-------------|
| B1 | **NO GRACE PERIODS** | Subscription expires → immediate disconnection + status change. Zero tolerance. |
| B2 | **Auto-renewal from balance** | If customer has `auto_renewal=1` and `balance >= plan.price`, auto-renew on expiry |
| B3 | **Immediate suspension** | Expired = suspended from MikroTik immediately. No manual override without admin action |
| B4 | **Audit everything** | Every admin/agent action creates a log entry (who, what, when, IP) |
| B5 | **Price as decimal** | Internally treat all prices as Decimal, even though DB stores varchar. Never float. |
| B6 | **Invoice format** | `INV-YYYYMMDD-XXXXX` (auto-generated, unique) |
| B7 | **Voucher codes** | Cryptographically random, uppercase alphanumeric, configurable length |
| B8 | **Router credentials** | Encrypted at rest with Fernet. Decrypted only at connection time |
| B9 | **Timezone** | Server timezone from `tbl_appconfig`. All dates stored as UTC, displayed in local |

---

## 5. Integrations

| Service | Type | Status |
|---------|------|--------|
| MySQL/MariaDB | Database | 🔵 Required |
| MikroTik RouterOS API | Network | 🔵 Required |
| SMTP Email | Notification | 🔵 Required |
| Telegram Bot | Notification | 🔵 Required |
| WhatsApp (Fonnte/WA Gateway) | Notification | 🟡 Optional |
| SMS (Twilio/AF Talking) | Notification | 🟡 Optional |
| PayPal | Payment | 🟡 Plugin |
| M-Pesa | Payment | 🟡 Plugin |
| Flutterwave | Payment | 🟡 Plugin |
| Paystack | Payment | 🟡 Plugin |
| Xendit | Payment | 🟡 Plugin |
| FreeRADIUS | Authentication | 🟡 Optional |

---

## 6. Application Architecture

```
Flask App (NuxBill)
├── app/
│   ├── __init__.py          # App factory
│   ├── config.py            # Configuration from .env
│   ├── extensions.py        # SQLAlchemy, Login, CSRF, Limiter
│   ├── models/              # SQLAlchemy ORM models
│   │   ├── customer.py
│   │   ├── plan.py
│   │   ├── transaction.py
│   │   ├── recharge.py
│   │   ├── router.py
│   │   ├── voucher.py
│   │   ├── user.py
│   │   ├── bandwidth.py
│   │   ├── payment_gateway.py
│   │   └── ...
│   ├── blueprints/          # Route handlers
│   │   ├── auth/            # Login/logout/register
│   │   ├── admin/           # Admin dashboard & management
│   │   ├── customer/        # Customer self-service portal
│   │   ├── agent/           # Agent/reseller portal
│   │   ├── api/             # REST API (JWT-protected)
│   │   └── webhooks/        # Payment gateway callbacks
│   ├── services/            # Business logic layer
│   │   ├── billing.py       # Recharge, expiration, renewal
│   │   ├── mikrotik.py      # RouterOS API wrapper
│   │   ├── notification.py  # Email, SMS, WhatsApp, Telegram
│   │   ├── voucher.py       # Voucher generation & activation
│   │   ├── payment.py       # Payment gateway orchestrator
│   │   └── scheduler.py     # APScheduler cron jobs
│   ├── templates/           # Jinja2 templates
│   │   ├── admin/
│   │   ├── customer/
│   │   ├── agent/
│   │   └── layouts/
│   └── static/              # CSS, JS, images
├── migrations/              # Alembic DB migrations
├── tests/                   # pytest test suite
├── .env                     # Secrets (never committed)
├── requirements.txt
├── run.py                   # Entry point
└── gemini.md                # This file
```

---

## 7. Maintenance Log

| Date | Change | Author |
|------|--------|--------|
| 2026-02-11 | Project initialized. Protocol 0 started. | System Pilot |
| 2026-02-11 | Discovery completed. Schema locked. Blueprint approved. | System Pilot |
