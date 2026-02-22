# 🎟️ Voucher System SOP

> Layer 1: Architecture Standard Operating Procedure
> Defines how vouchers are generated, managed, and activated.

---

## 1. Voucher Lifecycle

1.  **Generation:** Admin/Agent requests N vouchers for a specific Plan.
2.  **Creation:** System generates unique codes, stores them in `tbl_voucher` with `status='unused'`.
3.  **Distribution:** Vouchers are printed (thermal/PDF) or sent digitally.
4.  **Activation:** User enters code in Hotspot portal.
5.  **Consumption:** System validates code, activates plan, marks voucher `status='used'`, and logs `used_date` + `user` (MAC/User).

## 2. Code Generation Strategy

- **Format:** Configurable (e.g., `1234-5678` or `ABC-123`).
- **Uniqueness:** MUST be unique in `tbl_voucher`.
- **Entropy:** Use `secrets.choice` for cryptographically strong random chars.
- **Prefix:** Optional batch prefix.

## 3. Printing Formats

We support multiple print templates:
1.  **Thermal (58mm/80mm):** Compact, QR code optional.
2.  **A4/PDF:** Grid layout (e.g., 4x4) for mass printing.
3.  **CSV:** Export for external tools.

## 4. Activation Logic (Hotspot)

When a user submits a code:
1.  Check `tbl_voucher` where `code=?` AND `status='unused'`.
2.  If invalid: Return error "Invalid or used code".
3.  If valid:
    - Fetch associated `Plan`.
    - Create/Update `UserRecharge` (subscription).
    - Authenticate user on MikroTik via API (`/ip/hotspot/active/login`).
    - Mark voucher as `used` with timestamp and MAC/User.

---

## 5. Security & Audit

- **Generation Limit:** Max 500 per batch (prevent timeout).
- **Audit:** Log who generated the batch.
- **Cleanup:** Mechanism to delete old used vouchers (optional maintenance task).
