#!/bin/bash
#
# Knowledge Beacon - Captive Portal Configuration
# Sets up DNS and iptables rules for captive portal functionality
#

set -e

# Configuration
BEACON_IP="${BEACON_IP:-10.0.0.1}"
WIFI_INTERFACE="${WIFI_INTERFACE:-wlan0}"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log() { echo -e "${GREEN}[INFO]${NC} $1"; }
warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; exit 1; }

# Check root
[[ $EUID -ne 0 ]] && error "This script must be run as root"

log "Configuring Captive Portal"

# Flush existing rules
log "Resetting iptables rules..."
iptables -t nat -F
iptables -t mangle -F
iptables -F

# Allow established connections
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
iptables -A OUTPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# Allow loopback
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT

# Allow DHCP
iptables -A INPUT -i "$WIFI_INTERFACE" -p udp --dport 67 -j ACCEPT
iptables -A OUTPUT -o "$WIFI_INTERFACE" -p udp --sport 67 -j ACCEPT

# Allow DNS
iptables -A INPUT -i "$WIFI_INTERFACE" -p udp --dport 53 -j ACCEPT
iptables -A INPUT -i "$WIFI_INTERFACE" -p tcp --dport 53 -j ACCEPT

# Allow HTTP
iptables -A INPUT -i "$WIFI_INTERFACE" -p tcp --dport 80 -j ACCEPT

# Allow Kiwix port (8080)
iptables -A INPUT -i "$WIFI_INTERFACE" -p tcp --dport 8080 -j ACCEPT

# Allow Calibre-Web port (8083)
iptables -A INPUT -i "$WIFI_INTERFACE" -p tcp --dport 8083 -j ACCEPT

# Allow media server port (8084)
iptables -A INPUT -i "$WIFI_INTERFACE" -p tcp --dport 8084 -j ACCEPT

# Redirect all HTTP traffic to the beacon (captive portal)
# This catches any HTTP requests to external sites
iptables -t nat -A PREROUTING -i "$WIFI_INTERFACE" -p tcp --dport 80 -j DNAT --to-destination "$BEACON_IP:80"

# Redirect HTTPS (port 443) to HTTP for captive portal detection
# Note: This will cause certificate errors, but triggers portal detection
iptables -t nat -A PREROUTING -i "$WIFI_INTERFACE" -p tcp --dport 443 -j DNAT --to-destination "$BEACON_IP:80"

# Redirect DNS to local resolver
iptables -t nat -A PREROUTING -i "$WIFI_INTERFACE" -p udp --dport 53 -j DNAT --to-destination "$BEACON_IP:53"
iptables -t nat -A PREROUTING -i "$WIFI_INTERFACE" -p tcp --dport 53 -j DNAT --to-destination "$BEACON_IP:53"

# Enable masquerading
iptables -t nat -A POSTROUTING -o "$WIFI_INTERFACE" -j MASQUERADE

# Save rules
log "Saving iptables rules..."
if command -v iptables-save &>/dev/null; then
    iptables-save > /etc/iptables.rules

    # Create restore script
    cat > /etc/network/if-pre-up.d/iptables << 'EOF'
#!/bin/sh
iptables-restore < /etc/iptables.rules
exit 0
EOF
    chmod +x /etc/network/if-pre-up.d/iptables
fi

# Configure dnsmasq for captive portal
log "Configuring DNS for captive portal..."
if [[ -f /etc/dnsmasq.conf ]]; then
    # Ensure captive portal domains are redirected
    if ! grep -q "address=/#/$BEACON_IP" /etc/dnsmasq.conf; then
        echo "" >> /etc/dnsmasq.conf
        echo "# Captive portal - redirect all DNS to beacon" >> /etc/dnsmasq.conf
        echo "address=/#/$BEACON_IP" >> /etc/dnsmasq.conf
    fi
fi

# Restart dnsmasq to apply changes
systemctl restart dnsmasq 2>/dev/null || warn "Could not restart dnsmasq"

log "Captive Portal configured!"
echo ""
echo "All HTTP/DNS requests will now be redirected to $BEACON_IP"
echo ""
echo "How it works:"
echo "  1. Device connects to WiFi"
echo "  2. Device tries to reach the internet for captive portal check"
echo "  3. DNS resolves all domains to $BEACON_IP"
echo "  4. HTTP requests are captured and redirected"
echo "  5. Device shows 'Sign in to network' notification"
echo "  6. User clicks and sees the Knowledge Beacon landing page"
echo ""
