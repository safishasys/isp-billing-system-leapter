# NuxBill Configuration Guide

This guide explains how to configure environment variables, M-PESA, notifications, branding, and MikroTik routers.

---

## 1. Environment Variables (`.env`)

All configuration lives in a single `.env` file in the project root. **Never hardcode secrets.**

### Core Secrets
```env
# Flask & JWT (generate with: python -c "import secrets; print(secrets.token_hex(32))")
SECRET_KEY=<64-char-random-string>
JWT_SECRET_KEY=<different-64-char-random-string>

# Fernet Encryption Key (generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
# Used to encrypt router passwords and customer credentials
FERNET_KEY=<generated-fernet-key>
```

> **⚠️ FERNET_KEY is required.** Without it, all router and customer creation will fail. Generate one before first run.

### Database
```env
DB_HOST=localhost
DB_PORT=3306
DB_NAME=phpnuxbill
DB_USER=nuxbill
DB_PASS=StrongPassword123!
```

### Redis (Background Worker)
```env
REDIS_URL=redis://localhost:6379
```

In Docker, set to `redis://redis:6379` (handled automatically by `docker-compose.yml`).

### Security
```env
# Comma-separated list of allowed hostnames (TrustedHostMiddleware)
ALLOWED_HOSTS=wifi.example.com,api.example.com

# Comma-separated list of allowed CORS origins
CORS_ORIGINS=https://wifi.example.com

# Session security
SESSION_COOKIE_SECURE=1
```

> **⚠️ ALLOWED_HOSTS must match your domain.** If misconfigured, every request will get `400 Bad Request`.

---

## 2. M-PESA Integration (Daraja API)

To enable M-PESA STK Push and Callbacks, configure your credentials from the [Safaricom Daraja Portal](https://developer.safaricom.co.ke/).

### Configuration
```env
MPESA_CONSUMER_KEY=your_consumer_key_here
MPESA_CONSUMER_SECRET=your_consumer_secret_here
MPESA_PASSKEY=your_passkey_here
MPESA_SHORTCODE=174379
MPESA_CALLBACK_BASE_URL=https://your-domain.com
MPESA_ENV=sandbox
```

| Variable | Description |
|----------|-------------|
| `MPESA_CONSUMER_KEY` | From Daraja portal → My Apps |
| `MPESA_CONSUMER_SECRET` | From Daraja portal → My Apps |
| `MPESA_PASSKEY` | Generated for your shortcode in Daraja |
| `MPESA_SHORTCODE` | Your Paybill/Till number. Use `174379` for sandbox |
| `MPESA_CALLBACK_BASE_URL` | **Must be HTTPS** and publicly accessible |
| `MPESA_ENV` | `sandbox` for testing, `production` for live |

### Important Notes
- **Dev mode**: If `MPESA_CONSUMER_KEY` is not set, the system returns a mock response instead of crashing. You'll see `[DEV MODE]` in the API response.
- **Localhost**: M-PESA callbacks don't work on localhost. Use [ngrok](https://ngrok.com/) for testing: `ngrok http 5000`.
- **Callback URL**: The system automatically appends `/api/v2/payments/callback/mpesa` to your base URL.

---

## 3. Customize the App (Name, Branding)

### Company Name
1. Open `templates/layouts/base.html` (and `admin.html`, `customer.html`).
2. Search for `Nux<span>Bill</span>` and change it to your brand.

### Theme & Colors (Project Phoenix)
The application uses CSS Variables for theming. Change the entire color scheme in **one file**:

**File:** `static/css/theme_phoenix.css`

```css
:root {
    /* Primary Brand Colors */
    --accent-orange: #ff6b00;  /* Change to your brand color */
    
    /* Backgrounds */
    --bg-dark: #0f1118;
    --bg-card: #181b26;
    
    /* Text */
    --text-main: #ffffff;
    --text-muted: #8b949e;
}
```

### Logo
1. Place your logo (PNG/SVG) in `static/img/`.
2. In `templates/layouts/admin.html`, replace the brand text with:
   ```html
   <img src="{{ url_for('static', filename='img/logo.png') }}" alt="Logo" height="40">
   ```

---

## 4. SMS & Notifications

Currently, notifications print to console (stdout) to save costs during development.

### Enable Real SMS
To send real SMS (e.g., "Payment Received", "Voucher Code"), add an SMS gateway:

**File:** `app/services/notification.py`

**Example (Africa's Talking):**
```python
import africastalking

class NotificationService:
    @staticmethod
    def send_sms(to, message):
        username = "sandbox"  # or your username
        api_key = "your_api_key"
        
        africastalking.initialize(username, api_key)
        sms = africastalking.SMS
        
        try:
            sms.send(message, [to])
            return True
        except Exception as e:
            print(f"SMS Error: {e}")
            return False
```

### Notification Triggers
- **Voucher Creation**: Sends code to user (if phone provided)
- **Payment Success**: "Payment of KES X received. You are now active."
- **Account Expiry**: (Scheduled task) "Your internet expires tomorrow."

---

## 5. Deployment (Production)

See **[deployment_guide.md](deployment_guide.md)** for full instructions covering:
- **Ubuntu bare-metal** with systemd + Nginx
- **Docker** with docker-compose

Key requirements:
- **Database**: MySQL configured via `DB_*` env vars
- **Web Server**: Nginx reverse proxy → Gunicorn + Uvicorn workers
- **FreeRADIUS**: Required for hotspot authentication
- **SSL**: Required for M-PESA callbacks (use Certbot)
- **Redis**: Required for the ARQ background worker

### Quick Start (Docker)
```bash
cp .env.example .env
# Edit .env with your values
docker compose up -d --build
```

---

## 6. API Authentication

All `/api/v2/` endpoints require a valid JWT token. Tokens are issued when a user logs in through the Flask admin panel and stored in the `nuxbill_jwt` cookie.

### Passing the Token
The API accepts tokens in two ways:
1. **Cookie** (automatic from browser): `nuxbill_jwt=<token>`
2. **Authorization header** (for API clients): `Authorization: Bearer <token>`

### Roles
| Role | Access |
|------|--------|
| `admin` | Full CRUD on routers, customers, payments |
| (default) | Read-only access to own data |

### Rate Limiting
All endpoints are rate-limited to **200 requests/hour** per IP address globally.

---

## 7. MikroTik Router Configuration

Before adding a router to NuxBill, configure it to accept API connections and use the RADIUS server.

### 1. Create API User
```bash
/user add name=nuxbill_admin group=full password=StrongSecretPassword!
```
*Use this username/password when adding the router in NuxBill Admin.*

### 2. Enable API Service
```bash
/ip service set api disabled=no port=8728
```

### 3. Configure RADIUS Client
Point the router to your NuxBill server (where FreeRADIUS is running):
```bash
/radius add address=<NUXBILL_SERVER_IP> secret=testing123 service=hotspot,ppp
/ip hotspot profile set [find] use-radius=yes
/ppp aaa set use-radius=yes
```
*Replace `<NUXBILL_SERVER_IP>` with your server's IP. The secret `testing123` must match `clients.conf` on the server.*

### 4. Walled Garden (Optional)
Allow access to the captive portal without login:
```bash
/ip hotspot walled-garden ip add dst-address=<NUXBILL_SERVER_IP>
```

### 5. Auto-Reconnect (Session Persistence)
When a user walks out of WiFi range and comes back, you want them logged in automatically — no captive portal again.

**Recommended config (cookie-based):**
```bash
/ip hotspot profile set [find] \
    login-by=cookie,http-chap \
    cookie-lifetime=1d00:00:00 \
    keepalive-timeout=30s \
    idle-timeout=5m
```

| Setting | What it does |
|---------|-------------|
| `cookie-lifetime=1d` | Browser remembers login for 24 hours. User returns → auto-logged in. |
| `keepalive-timeout=30s` | How often MikroTik checks if the client is still connected. |
| `idle-timeout=5m` | Disconnect idle clients after 5 minutes (frees resources, but cookie stays valid). |

**MAC-based auto-login** (no browser needed — works for IoT/devices without browsers):
```bash
/ip hotspot profile set [find] mac-cookie-lifetime=1d00:00:00
```

> ⚠️ MAC-based login is less secure (MAC addresses can be spoofed). Use cookie-based for public hotspots.

Since NuxBill uses RADIUS for authentication, the session validity is also controlled server-side. Even if MikroTik forgets the cookie, FreeRADIUS will re-authorize the user if their plan is still active.

### 6. Fixing Sticky Clients (Signal-Strength Roaming)
**Problem:** A phone stays connected to a far-away AP with horrible signal (-85dBm) instead of switching to the closer AP (-45dBm). The user complains about slow internet despite standing next to an access point.

**Fix:** Force-disconnect clients with weak signal so they reconnect to the nearest AP.

```bash
# On EACH router/AP:
/interface wireless access-list add \
    signal-range=-120..-75 \
    action=reject \
    comment="Kick weak clients to force roaming"
```

This rejects any client whose signal drops below **-75dBm**. Their device will auto-scan and connect to the stronger AP.

**Tuning the threshold:**

| Environment | Threshold | Why |
|-------------|-----------|-----|
| Dense urban / mall | `-70` | APs are close together, aggressive roaming |
| Office / campus | `-75` | Balanced — good default |
| Rural / sparse APs | `-80` | APs far apart, be lenient |

> **Tip:** Test by walking between APs with your phone's WiFi analyzer. Note the signal where handoff *should* happen, then set the threshold 5dBm above that.

### 7. CAPsMAN (Multi-AP Centralized Roaming)
If you manage **3+ APs**, use CAPsMAN (or WiFiWave2 on RouterOS 7) for seamless roaming instead of per-AP access lists.

**On the CAPsMAN controller:**
```bash
# Set up centralized config
/caps-man configuration add \
    name=nuxbill-wifi \
    ssid=NuxBill-WiFi \
    country=kenya \
    channel.frequency=2412,2437,2462 \
    datapath.client-to-client-forwarding=yes

# Signal-based roaming rule
/caps-man access-list add \
    signal-range=-120..-75 \
    action=reject \
    allow-signal-out-of-range=10s \
    comment="Force roaming with 10s grace period"
```

The `allow-signal-out-of-range=10s` is key — it gives the client 10 seconds of weak signal before kicking. This prevents *flapping* (rapid disconnect/reconnect when signal hovers near the threshold).

**On each AP (CAP):**
```bash
/interface wireless cap set enabled=yes \
    caps-man-addresses=<CONTROLLER_IP> \
    discovery-interfaces=bridge
```

> **NuxBill impact:** None. Roaming is handled entirely at the MikroTik/CAPsMAN level. RADIUS sessions persist across APs since the controller manages authentication centrally.

---

## 8. Mixed Vendor Topology (Ruckus + MikroTik/Ubiquiti)

If you have a hybrid network with both **Ruckus APs** (e.g., T610) and **MikroTik bridges** (e.g., NanoStation Loco M2), NuxBill handles them simultaneously using **Dual Portals**.

### How It Works
Both systems share the same database (Plans, Vouchers, Users), but use different login pages tailored to their hardware.

| Hardware | Client Flow | Login URL |
|----------|-------------|-----------|
| **Ruckus T610** | Connects to Ruckus AP → Redirected by AP | `http://<IP>/ruckus/login` |
| **Loco M2 (Bridge) + MikroTik** | Connects to M2 → Traffic hits MikroTik → Redirected by MikroTik | `http://<IP>/hotspot/login` |

### Configuration Rules
1. **MikroTik Router**: Configure Hotspot on the interface facing the M2s. Keep the Ruckus APs on a *separate* interface (or VLAN) that does **NOT** have MikroTik Hotspot enabled (so Ruckus can handle its own portal).
2. **Ruckus AP**: Configure "External Hotspot" pointing to `/ruckus/login`.
3. **Loco M2**: Set to **Bridge Mode**. Do not enable its internal router/DHCP.

> **Result:** A user can buy a voucher on the Ruckus portal, walk over to the M2 area, and log in with the *same voucher* on the MikroTik portal.

---

## 9. Anti-Tethering (Block Sharing)

To prevent users from buying one voucher and sharing it via their phone's hotspot (tethering), you can enforce **TTL=1** on the MikroTik.

### How It Works
1.  MikroTik sends data to the user's phone with Time-To-Live (TTL) set to **1**.
2.  The phone receives it and consumes it (TTL=1 is valid).
3.  If the phone tries to route that packet to a tethered laptop, it decrements the TTL to **0**.
4.  The packet expires and is dropped. The laptop gets no internet.

### Configuration (MikroTik)
Run this command in the Terminal. Replace `bridge-hotspot` with your actual hotspot interface name.

```bash
/ip firewall mangle
add chain=postrouting out-interface=bridge-hotspot action=change-ttl new-ttl=set:1 passthrough=yes comment="Anti-Tethering: Force TTL=1"
```

> **Note:** This blocks *most* tethering (Android/iOS). Advanced users with VPNs or custom TTL settings on laptops might bypass it, but it stops 95% of sharing.

---

## 10. Smart TVs & Game Consoles (Bypass Login)

Devices like Smart TVs, PlayStation, and Xbox often cannot open the captive portal login page. NuxBill solves this with a **"Link Device"** feature.

### How It Works
1.  User logs in on their phone.
2.  On the "Status" page, they click **"Connect Smart TV"**.
3.  They enter the TV's MAC address (e.g., `AA:BB:CC:11:22:33`).
4.  NuxBill authorizes that MAC address in RADIUS.
5.  The TV connects to WiFi and gets internet instantly (Bypassing the login page).

### Configuration (MikroTik)
For this to work, you must enable **MAC Authentication** on your Hotspot Profile.

```bash
/ip hotspot profile set [find] login-by=mac,cookie,http-chap
```

*   **Logic:** The router first checks if the device's MAC is authorized (RADIUS).
    *   **Yes (Linked TV):** Logs in automatically.
    *   **No (New Phone):** Shows the Login Page (HTTP-CHAP).
