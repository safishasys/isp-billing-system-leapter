# 🔍 Findings — findings.md

> Research, discoveries, and constraints uncovered during the project.

---

## 1. What is phpnuxbill?

**PHPNuxBill** is an open-source **PHP Mikrotik Billing** system for ISP/hotspot operators. It manages:
- Voucher generation & sales
- Customer self-registration
- Hotspot & PPPoE service provisioning
- Balance-based auto-renewal
- Payment gateway integration
- MikroTik router management via API
- FreeRADIUS integration (optional)
- Multi-language, multi-router support

**Stack:** PHP 8.2+ / MySQL / MikroTik RouterOS API
**License:** GPL v2+

---

## 2. Complete Database Schema (from `install/phpnuxbill.sql`)

### 2.1 Core Tables

#### `tbl_customers` — End users/subscribers
| Column | Type | Notes |
|--------|------|-------|
| `id` | int PK AUTO_INCREMENT | |
| `username` | varchar(45) | Login username |
| `password` | varchar(45) | Login password |
| `pppoe_username` | varchar(32) | PPPoE login |
| `pppoe_password` | varchar(45) | PPPoE password |
| `pppoe_ip` | varchar(32) | Static PPPoE IP |
| `fullname` | varchar(45) | |
| `address` | mediumtext | |
| `city` | varchar(255) | |
| `district` | varchar(255) | |
| `state` | varchar(255) | |
| `zip` | varchar(10) | |
| `phonenumber` | varchar(20) | |
| `email` | varchar(128) | |
| `coordinates` | varchar(50) | lat/lng |
| `account_type` | enum('Business','Personal') | |
| `balance` | decimal(15,2) | Deposit balance |
| `service_type` | enum('Hotspot','PPPoE','Others') | |
| `auto_renewal` | tinyint(1) | Auto renew from balance |
| `status` | enum('Active','Banned','Disabled','Inactive','Limited','Suspended') | |
| `created_by` | int | Admin ID |
| `created_at` | timestamp | |
| `last_login` | datetime | |
| `photo` | varchar(128) | |

#### `tbl_plans` — Internet service plans/packages
| Column | Type | Notes |
|--------|------|-------|
| `id` | int PK AUTO_INCREMENT | |
| `name_plan` | varchar(40) | Plan display name |
| `id_bw` | int | FK → tbl_bandwidth |
| `price` | varchar(40) | Price in currency |
| `price_old` | varchar(40) | Strike-through price |
| `type` | enum('Hotspot','PPPOE','Balance') | Service type |
| `typebp` | enum('Unlimited','Limited') | Bandwidth type |
| `limit_type` | enum('Time_Limit','Data_Limit','Both_Limit') | |
| `time_limit` | int unsigned | |
| `time_unit` | enum('Mins','Hrs') | |
| `data_limit` | int unsigned | |
| `data_unit` | enum('MB','GB') | |
| `validity` | int | Duration |
| `validity_unit` | enum('Mins','Hrs','Days','Months','Period') | |
| `shared_users` | int | Multi-login limit |
| `routers` | varchar(32) | Router name |
| `is_radius` | tinyint(1) | RADIUS mode |
| `pool` | varchar(40) | IP pool |
| `plan_expired` | int | Expired plan redirect |
| `expired_date` | tinyint(1) | Day of month for billing |
| `enabled` | tinyint(1) | Active/disabled |
| `prepaid` | enum('yes','no') | Prepaid flag |
| `plan_type` | enum('Business','Personal') | |
| `device` | varchar(32) | Device handler class |
| `on_login` | text | MikroTik login script |
| `on_logout` | text | MikroTik logout script |

#### `tbl_transactions` — Payment/recharge records
| Column | Type | Notes |
|--------|------|-------|
| `id` | int PK AUTO_INCREMENT | |
| `invoice` | varchar(25) | Invoice number |
| `username` | varchar(32) | Customer username |
| `user_id` | int | FK → tbl_customers |
| `plan_name` | varchar(40) | Snapshot of plan name |
| `price` | varchar(40) | Amount paid |
| `recharged_on` | date | Activation date |
| `recharged_time` | time | Activation time |
| `expiration` | date | Expiry date |
| `time` | time | Expiry time |
| `method` | varchar(128) | Payment method |
| `routers` | varchar(32) | Router name |
| `type` | enum('Hotspot','PPPOE','Balance') | |
| `note` | varchar(256) | Notes |
| `admin_id` | int | Who processed |

#### `tbl_user_recharges` — Active subscriptions (current state)
| Column | Type | Notes |
|--------|------|-------|
| `id` | int PK AUTO_INCREMENT | |
| `customer_id` | int | FK → tbl_customers |
| `username` | varchar(32) | |
| `plan_id` | int | FK → tbl_plans |
| `namebp` | varchar(40) | Plan name snapshot |
| `recharged_on` | date | Start date |
| `recharged_time` | time | |
| `expiration` | date | Expiry date |
| `time` | time | Expiry time |
| `status` | varchar(20) | 'on' = active, 'off' = expired |
| `method` | varchar(128) | Payment method |
| `routers` | varchar(32) | |
| `type` | varchar(15) | Hotspot/PPPOE |
| `admin_id` | int | |

### 2.2 Infrastructure Tables

#### `tbl_routers` — MikroTik routers
| Column | Type | Notes |
|--------|------|-------|
| `id` | int PK | |
| `name` | varchar(32) | Unique router name |
| `ip_address` | varchar(128) | IP:port |
| `username` | varchar(50) | RouterOS login |
| `password` | varchar(60) | RouterOS password |
| `description` | varchar(256) | |
| `coordinates` | varchar(50) | GPS |
| `status` | enum('Online','Offline') | |
| `last_seen` | datetime | Last heartbeat |
| `coverage` | varchar(8) | Coverage radius |
| `enabled` | tinyint(1) | |

#### `tbl_bandwidth` — Speed profiles
| Column | Type | Notes |
|--------|------|-------|
| `id` | int PK | |
| `name_bw` | varchar(255) | e.g., "10Mbps/5Mbps" |
| `rate_down` / `rate_down_unit` | int / enum | Download speed |
| `rate_up` / `rate_up_unit` | int / enum | Upload speed |
| `burst` | varchar(128) | MikroTik burst config |

#### `tbl_pool` — IP address pools
| Column | Type | Notes |
|--------|------|-------|
| `id` | int PK | |
| `pool_name` | varchar(40) | |
| `local_ip` | varchar(40) | |
| `range_ip` | varchar(40) | |
| `routers` | varchar(40) | |

### 2.3 Payment & Financial Tables

#### `tbl_payment_gateway` — Pending/completed PG transactions
| Column | Type | Notes |
|--------|------|-------|
| `id` | int PK | |
| `username` | varchar(32) | |
| `user_id` | int | |
| `gateway` | varchar(32) | 'xendit', 'midtrans', etc. |
| `gateway_trx_id` | varchar(512) | External TXN ID |
| `plan_id` | int | |
| `plan_name` | varchar(40) | |
| `routers_id` | int | |
| `routers` | varchar(32) | |
| `price` | varchar(40) | |
| `pg_url_payment` | varchar(512) | Payment URL |
| `payment_method` | varchar(32) | |
| `payment_channel` | varchar(32) | |
| `pg_request` | text | Raw request JSON |
| `pg_paid_response` | text | Raw response JSON |
| `expired_date` | datetime | Payment link expiry |
| `created_date` | datetime | |
| `paid_date` | datetime | |
| `trx_invoice` | varchar(25) | Links to tbl_transactions |
| `status` | tinyint(1) | 1=unpaid, 2=paid, 3=failed, 4=canceled |

#### `tbl_coupons` — Discount codes
| Column | Type | Notes |
|--------|------|-------|
| `id` | int PK | |
| `code` | varchar(50) UNIQUE | |
| `type` | enum('fixed','percent') | |
| `value` | decimal(10,2) | |
| `description` | text | |
| `max_usage` / `usage_count` | int | |
| `status` | enum('active','inactive') | |
| `min_order_amount` | decimal(10,2) | |
| `max_discount_amount` | decimal(10,2) | |
| `start_date` / `end_date` | date | |

### 2.4 Voucher & Messaging Tables

#### `tbl_voucher` — Prepaid voucher codes
| Column | Type | Notes |
|--------|------|-------|
| `id` | int PK | |
| `type` | enum('Hotspot','PPPOE') | |
| `routers` | varchar(32) | |
| `id_plan` | int | FK → tbl_plans |
| `code` | varchar(55) | Voucher code |
| `user` | varchar(45) | Used by (username) |
| `status` | varchar(25) | 'unused' / 'used' |
| `created_at` | timestamp | |
| `used_date` | datetime | |
| `generated_by` | int | Admin ID |

#### `tbl_customers_inbox` — In-app messaging
#### `tbl_message_logs` — SMS/Email/WhatsApp log

### 2.5 System Tables

- `tbl_appconfig` — Key-value settings (company name, currency, timezone, etc.)
- `tbl_logs` — Activity/audit log
- `tbl_users` — Admin/Agent/Sales accounts (user_type: SuperAdmin, Admin, Report, Agent, Sales)
- `tbl_customers_fields` — Custom fields for customers
- `tbl_meta` — Generic metadata for any table
- `tbl_widgets` — Dashboard widget config
- `tbl_odps` — ODPs (fiber tracking)
- `tbl_port_pool` — Public IP / port management
- `rad_acct` — RADIUS accounting records

---

## 3. Key Business Logic (from `cron.php`)

### 3.1 Expiration Flow
1. Cron runs every 4 hours (or every 5 mins for hourly vouchers)
2. Finds all `tbl_user_recharges` where `status='on'` AND `expiration <= today`
3. For each expired user:
   - Disconnects from MikroTik via device handler
   - Sends notification (WhatsApp/Email/Telegram)
   - Sets `status = 'off'`

### 3.2 Auto-Renewal Flow
1. If `enable_balance = 'yes'` AND customer `auto_renewal = 1`
2. Checks if customer `balance >= plan price`
3. If yes: recharges user, deducts balance
4. If no: stays expired, sends failure notification to Telegram

### 3.3 Router Monitoring
- Cron checks each enabled router via fsockopen on port 8728
- Updates `status` (Online/Offline) and `last_seen`
- Sends email + Telegram alerts for offline routers

### 3.4 RADIUS Interim Updates
- Marks stale RADIUS sessions (Interim-Update/Start) as 'Stop' after configurable interval

---

## 4. User Roles
| Role | Description |
|------|-------------|
| SuperAdmin | Full access |
| Admin | Management access |
| Report | Read-only reporting |
| Agent | Reseller-level access |
| Sales | Sales/voucher operations |

Customer roles are separate (in `tbl_customers`).

---

## 5. Supported Payment Gateways (via plugins)
- Xendit, Midtrans, Duitku (Indonesia)
- PayPal, Flutterwave, Paystack (Africa/Global)
- bKash (Bangladesh), M-Pesa
- Tripay, Thawani, UMSPay, PaymeTrust, Swahilies

---

## 6. Notification Channels
- **WhatsApp** → Customer notifications
- **Telegram** → Admin alerts
- **Email** → Via SMTP
- **SMS** → For login validation
- **In-app** → `tbl_customers_inbox`

---

## 7. Key Observations & Constraints

1. **No REST API** — phpnuxbill is a traditional PHP app with no native REST API. Flask must connect directly to the DB or build API endpoints itself.
2. **Password storage** — Uses SHA1 hash (no salt visible). Weak by modern standards.
3. **Price as varchar** — `price` fields are `varchar(40)`, not decimal. Must cast in Flask.
4. **Router names as FKs** — Plans reference routers by `name` (varchar), not by `id`. Fragile.
5. **Denormalized snapshots** — Transactions store `plan_name`, `username`, `routers` as copies, not FK references.
6. **ORM: Idiorm/Paris** — PHP uses a lightweight ORM wrapping PDO.
7. **Plugin system** — Payment gateways and plugins are PHP files loaded dynamically.
8. **Cron-dependent** — Expiration/renewal logic is entirely cron-based, not event-driven.
9. **Multi-tenant via routers** — Each plan is scoped to a specific router.
