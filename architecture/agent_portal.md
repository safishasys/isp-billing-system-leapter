# 🕵️ Agent Portal SOP — architecture/agent_portal.md

> **Goal**: Empower field agents/resellers to manage sales, customers, and recharges autonomously.

---

## 1. Overview

The Agent Portal is a constrained interface for staff with `user_type='Agent'`.
Unlike Admins, Agents **cannot** delete data, change system configs, or see global revenue.
They **can** only see their own sales, their assigned customers, and perform operational tasks.

### Key Features
1.  **Sales Dashboard**: View their daily/monthly sales and commission (if applicable).
2.  **Quick Recharge**: Collect cash from a user and recharge their account immediately.
3.  **Sell Vouchers**: View assigned vouchers and mark them as sold (or print them).
4.  **Customer Registration**: "Onboarding" flow — quick form to add a new customer and activate a plan.

---

## 2. Architecture

### 2.1 Access Control
- **URL**: `/agent/login` (Standard Auth with `user_type=Agent` check).
- **Decorator**: `@agent_required` (Ensures user is Agent or SuperAdmin).

### 2.2 Routes (`app/blueprints/agent/`)
| Method | Route | Description |
|--------|-------|-------------|
| GET | `/dashboard` | Sales stats (Today/Month), Quick Actions. |
| GET/POST | `/customers/add` | Simplified "New Customer" form. |
| GET/POST | `/recharge` | "Cash Recharge" flow. Inputs: user, plan. Deducts from Agent Balance? |
| GET | `/sales` | History of transactions performed by this agent. |

**Note on "Agent Balance"**:
For MVP, we assume Agents collect cash and are reconciled manually.
(Advanced: Agents have a "Wallet" they pre-load money into, and sales deduct from it. We will stick to **Trust Model (Manual Reconciliation)** for Phase 3 to keep it simple, unless requested otherwise).

### 2.3 Database Impact
- **`tbl_transactions`**: `admin_id` field tracks WHICH agent performed the sale.
- **`tbl_customers`**: `created_by` field tracks WHICH agent brought the customer.

---

## 3. UI/UX Design

**Theme**: Phoenix Dark (Consistent with Admin).
**Focus**: Mobile-First (Large buttons, clear inputs) as agents use phones/tablets.

### 3.1 Dashboard Layout
- **Top Card**: Total Sales Today (Big Number).
- **Action Grid**:
    - [ ➕ New Customer ]
    - [ ⚡ Quick Recharge ]
    - [ 🎟️ Vouchers ]
- **Recent Activity List**: Last 5 actions.

---

## 4. Workflows

### 4.1 "Door-to-Door" Registration
1. Agent meets client.
2. Logins to Portal -> "New Customer".
3. Enters Name, Phone, Address.
4. Selects "Installation Plan" (if exists) or "Monthly Plan".
5. **Auto-provisioning**: System creates user in DB + MikroTik.
6. Returns "Connection Success". Agent collects cash.

### 4.2 Cash Recharge
1. Existing user pays Agent cash.
2. Agent goes to "Quick Recharge".
3. Searches User (by username/phone).
4. Selects Plan.
5. Confirms.
6. System activates Plan + logs Transaction (tagged with Agent ID).
