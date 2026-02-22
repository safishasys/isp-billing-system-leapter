# MikroTik Setup Script for VVL Wi-Fi
# Generated for Router: {{ router.name }}
# Server IP: {{ server_ip }}

/log info "Starting VVL Onboarding Script..."

# 1. Create API User
/user add name={{ router.username }} group=full password={{ password }} comment="VVL Admin API"

# 2. Enable API Service
/ip service set api disabled=no port=8728

# 3. Configure RADIUS Client
/radius remove [find comment="VVL-RADIUS"]
/radius add address={{ server_ip }} secret={{ radius_secret }} service=hotspot,ppp timeout=3000ms comment="VVL-RADIUS"

# 4. Enable RADIUS for Hotspot & PPP
/ip hotspot profile set [find] use-radius=yes
/ppp aaa set use-radius=yes

# 5. Walled Garden (Allow access to VVL Portal)
/ip hotspot walled-garden ip add dst-address={{ server_ip }} comment="VVL Portal"

# 6. Optional: Basic Hotspot Setup (Commented out)
# /ip hotspot setup ...

/log info "VVL Onboarding Complete!"
