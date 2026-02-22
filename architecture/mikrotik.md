# 📡 MikroTik Integration SOP

> Layer 1: Architecture Standard Operating Procedure
> Defines how NuxBill communicates with MikroTik RouterOS.

---

## 1. Connection Protocol

- **Library:** `librouteros` (API Port 8728).
- **Credentials:** Stored in `tbl_routers`.
- **Security:** Router passwords in DB are **Fernet Encrypted**.

## 2. User Provisioning

We support two modes: **Hotspot** and **PPPoE**.

### 2.1 Password Strategy
- **Web Portal Access:** Uses `tbl_customers.password` (Bcrypt).
- **Router Network Access:** Uses `tbl_customers.pppoe_password` (Fernet Encrypted).
  - *Reason:* RouterOS requires plaintext password setting. We store it encrypted and decrypt only when provisioning.

### 2.2 Enabling User (Recharge)
1.  **Decrypt** router password (`pppoe_password`).
2.  **Connect** to Router API.
3.  **Check** if user exists:
    - **Hotspot:** `/ip/hotspot/user/print` where `name=username`.
    - **PPPoE:** `/ppp/secret/print` where `name=username`.
4.  **Action:**
    - If exists: **Enable** and **Update** (set profile, password).
    - If missing: **Add** new user.
5.  **Kick:** Call `/ip/hotspot/active/remove` or `/ppp/active/remove` to force reconnection with new profile.

### 2.3 Disabling User (Expiration)
1.  **Connect** to Router API.
2.  **Disable** user (Set `disabled=yes`).
3.  **Kick** active session (Critical: otherwise they stay online until logout).

---

## 3. Profiles vs Limits

- **Plan Name** = **RouterOS Profile Name**.
- We assume Profiles (bw limits) are already created on RouterOS.
- NuxBill *can* create profiles, but primary sync is User -> Profile assignment.

## 4. Health Checks

- **Ping:** Simple socket connect to API port.
- **Resource:** `/system/resource/print` (CPU, Uptime).
