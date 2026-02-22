# 💰 Billing Engine SOP

> Layer 1: Architecture Standard Operating Procedure
> Defines how subscriptions are activated, tracked, and expired.

---

## 1. Subscription Model

A customer has **one** active subscription at a time, tracked in `tbl_user_recharges` with `status='on'`.
- Why `tbl_user_recharges`? Legacy compatibility.
- Why only one? Simplifies logic. Upgrades overwrite current plan.

## 2. Recharge Process

When a customer is recharged (via Admin, Voucher, or Payment Gateway):
1.  **Validate:** Plan exists and is enabled.
2.  **Calculate Expiry:** `now + plan_validity`.
3.  **Transaction Record:** Create immutable row in `tbl_transactions` (Invoice: `INV-YYYYMMDD-XXXXX`).
4.  **Update Subscription:**
    - If active subscription exists: **Extend or Overwrite?**
      - **Policy:** **Overwrite**. Starting fresh is safer and clearer for prepaid logic.
      - Update `tbl_user_recharges` with new plan, new expiry.
    - If no active subscription: Insert new row.
5.  **Provisioning:** Call MikroTik Service (Hotspot/PPPoE) to enable user.
6.  **Notification:** Send "Recharge Successful" via Email/SMS/Telegram.

## 3. Expiration Logic (The "Reaper")

A background job runs every **60 seconds**:
1.  **Query:** `SELECT * FROM tbl_user_recharges WHERE status='on' AND expiration <= NOW()`.
2.  **Loop:** For each expired user:
    - **Check Auto-Renewal:**
      - If `auto_renewal=1` AND `balance >= plan_price`:
        - Deduct balance.
        - Run Recharge Process (Step 2).
        - Log "Auto-renewed".
      - Else:
        - **Disconnect:** Call MikroTik Service to remove/disable user.
        - **Update Status:** Set `status='off'` in DB.
        - **Notification:** Send " Service Expired" alert.
        - Log "Expired & Disconnected".

## 4. Time Precision

- **Database:** Stores `expiration` as `DATE` + `time` as `TIME`.
- **Logic:** Must combine `DATE + TIME` for precise comparison.
- **Timezone:** Everything in Server Local Time (naive) simply because legacy PHP app likely did. Ideally UTC, but matching legacy behavior is safer for data migration.
