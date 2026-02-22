# 🌐 REST API SOP — architecture/api.md

> **Goal**: Provide a secure, JSON-based interface for mobile apps and external integrations.

---

## 1. Overview
- **Base URL**: `/api/v1`
- **Format**: JSON
- **Auth**: JWT (Bearer Token) for User actions; API Key for Server-to-Server (optional).

### 1.1 Response Envelope
All responses must follow this structure (as per `gemini.md`):
```json
{
  "status": "success | error",
  "message": "Human-readable message",
  "data": { ... },
  "meta": { "timestamp": "...", "page": 1 }
}
```

---

## 2. Authentication Flow
1. **Login**: POST `/api/v1/auth/login`
   - Body: `{"username": "...", "password": "..."}`
   - Response: `{"token": "JWT_STRING", "user": {...}}`
2. **Authenticated Requests**:
   - Header: `Authorization: Bearer <JWT_STRING>`

---

## 3. Endpoints

### 3.1 Auth (`/api/v1/auth`)
- `POST /login`: Authenticates customer (or agent) and returns Token.

### 3.2 Customer (`/api/v1/customer`) — Requires User Token
- `GET /profile`: Returns user details & balance.
- `GET /plans`: List available plans.
- `POST /recharge`: Initiate M-PESA payment.
  - Body: `{"plan_id": 1, "phone": "254..."}`

### 3.3 Public (`/api/v1/public`)
- `GET /status`: Health check.
- `POST /callback/mpesa`: (Already implemented in Sprint 6).

---

## 4. Implementation Details
- **JWT**: Use basic PyJWT (or `flask-jwt-extended` if needed, but we'll use a simple helper for minimal deps).
  - *Decision*: We will implement a lightweight JWT wrapper in `app/utils/jwt_util.py` to avoid heavy dependencies if possible, or use `pyjwt`. `gemini.md` mentions JWT.
- **CSRF Exemption**: All `/api/*` routes must be exempt from CSRF (handled in `app/extensions.py` via `csrf.exempt`).

---

## 5. Security Check
- **Rate Limiting**: 20 requests/minute (stricter than web).
- **Output**: Never expose internal IDs or raw errors.
