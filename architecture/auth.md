# 🔐 Authentication & Security SOP

> Layer 1: Architecture Standard Operating Procedure
> Defines how NuxBill handles identity, access control, and secrets.

---

## 1. Authentication Strategy

NuxBill supports two distinct user types with separate login flows but shared security principles:

1. **Staff Users** (`tbl_users`): Admins, Agents, Sales.
2. **Customers** (`tbl_customers`): End-users/Subscribers.

### 1.1 Password Hashing & Migration
- **Algorithm:** bcrypt (cost=12) via `app.services.auth.AuthService`.
- **Legacy Support:** phpnuxbill uses SHA1. NuxBill supports SHA1 verification but **migrates to bcrypt transparently** on first successful login.
- **Enforcement:** All new passwords MUST be bcrypt.

### 1.2 Session Management
- **Library:** Flask-Login.
- **Protection:** `SESSION_COOKIE_HTTPONLY=True`, `SESSION_COOKIE_SECURE=True` (in prod), `SESSION_COOKIE_SAMESITE='Lax'`.
- **Timeout:** 1 hour inactivity (configurable).

---

## 2. Authorization (RBAC)

Access is controlled via decorators in `app.utils.decorators`.

| Role | Access Level | Decorator |
|------|--------------|-----------|
| **SuperAdmin** | Full system access | `@superadmin_required` |
| **Admin** | Manage users, plans, routers | `@admin_required` |
| **Agent** | Manage own customers, sell vouchers | `@agent_required` |
| **Sales** | Sell vouchers only | `@sales_required` |
| **Customer** | Self-service portal only | `@customer_required` |

**Rule:** Deny by default. Every route must have a login requirement or be explicitly public (like login page).

---

## 3. Data Protection

### 3.1 CSRF Protection
- **Library:** Flask-WTF `CSRFProtect`.
- **Scope:** All POST/PUT/DELETE requests in browser sessions.
- **Exception:** `/api/*` routes (stateless).

### 3.2 API Security
- **Type:** JSON Web Tokens (JWT).
- **Format:** `Authorization: Bearer <token>`
- **Scope:** `/api/v1/*` routes only.
- **Rate Limit:** Stricter limits (e.g. 60/min) per API key.

### 3.3 Secrets Management
- **Storage:** `.env` file (never committed).
- **Encryption:** Router passwords in DB are encrypted at rest using **Fernet** (symmetric encryption).
- **Key:** `FERNET_KEY` in `.env`.

---

## 4. Audit Logging

**Rule:** Every privileged action MUST be logged to `tbl_logs`.

- **Log Format:** `[Actor] performed [Action] on [Target]`.
- **Fields:** Timestamp, User ID, IP Address, Action Type, Description.
- **Implementation:** `Log.add(type, description, user_id, ip)` called in service layer.

---

## 5. Deployment Security Checklist

Before go-live:
- [ ] `FLASK_DEBUG=0`
- [ ] `SESSION_COOKIE_SECURE=1`
- [ ] `FERNET_KEY` is backed up securely.
- [ ] Default `admin` password changed.
