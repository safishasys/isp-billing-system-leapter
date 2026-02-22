# 📊 Admin Dashboard Architecture SOP

> Layer 1: Architecture Standard Operating Procedure
> Defines the structure and data flow for the Admin Dashboard.

---

## 1. Overview

The Admin Dashboard is the command center for NuxBill. It provides:
1.  **High-level Metrics:** Real-time snapshot of business health (Revenue, Active Users, Online Routers).
2.  **Quick Actions:** Shortcuts to common tasks (Add User, Recharge).
3.  **System Health:** Status of critical services (MikroTik connectivity, Database).

## 2. Data Sources & Caching

Dashboard queries can be expensive. We use a **Fetch-on-Demand** strategy with optional caching for heavy stats.

### 2.1 Key Metrics
| Metric | Source Table | Calculation | Update Freq |
|--------|--------------|-------------|-------------|
| **Monthly Revenue** | `tbl_transactions` | Sum `price` where `recharged_on` in current month | Real-time |
| **Active Users** | `tbl_user_recharges` | Count where `status='on'` | Real-time |
| **Online Routers** | `tbl_routers` | Count where `status='Online'` | Real-time |
| **Expiring Soon** | `tbl_user_recharges` | List where `expiration` <= 3 days | Real-time |

### 2.2 Service Layer (`app.services.dashboard`)
All dashboard logic resides in `DashboardService`.
- `get_stats()`: Returns a dictionary of aggregate numbers.
- `get_revenue_chart_data()`: Returns JSON for the revenue graph (last 7-30 days).
- `get_recent_activity()`: Returns 5 most recent logs/transactions.

---

## 3. UI/UX Strategy

- **Layout:** Grid-based (Cards).
- **Visuals:** Use Chart.js for revenue trends.
- **Responsiveness:** Must work on mobile (admins often check from phone).
- **HTMX:** Use HTMX for auto-refreshing stats without page reload (e.g., `hx-trigger="every 60s"`).

## 4. Security

- **Access:** Strictly `@admin_required`.
- **Data Scoping:** Admins see ALL data. Agents (if they had a dashboard) would only see THEIR customers.
