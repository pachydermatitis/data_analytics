#!/bin/bash
#
# Knowledge Beacon - WiFi Access Point Configuration
# Configures the Raspberry Pi as a WiFi access point
#

set -e

# Configuration
WIFI_INTERFACE="${WIFI_INTERFACE:-wlan0}"
BEACON_IP="${BEACON_IP:-10.0.0.1}"
BEACON_SSID="${BEACON_SSID:-Free Knowledge Beacon}"
BEACON_CHANNEL="${BEACON_CHANNEL:-7}"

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

# Check if WiFi interface exists
if ! ip link show "$WIFI_INTERFACE" &>/dev/null; then
    error "WiFi interface $WIFI_INTERFACE not found"
fi

log "Configuring WiFi Access Point on $WIFI_INTERFACE"

# Stop services
log "Stopping network services..."
systemctl stop hostapd 2>/dev/null || true
systemctl stop dnsmasq 2>/dev/null || true
systemctl stop dhcpcd 2>/dev/null || true

# Disable WiFi country restrictions (if needed)
if [[ -f /etc/default/crda ]]; then
    sed -i 's/^REGDOMAIN=$/REGDOMAIN=US/' /etc/default/crda
fi

# Configure static IP
log "Setting static IP address..."
ip addr flush dev "$WIFI_INTERFACE"
ip addr add "$BEACON_IP/24" dev "$WIFI_INTERFACE"
ip link set "$WIFI_INTERFACE" up

# Create hostapd configuration
log "Creating hostapd configuration..."
cat > /etc/hostapd/hostapd.conf << EOF
# Knowledge Beacon WiFi Access Point
interface=$WIFI_INTERFACE
driver=nl80211
ssid=$BEACON_SSID
hw_mode=g
channel=$BEACON_CHANNEL
ieee80211n=1
wmm_enabled=1
auth_algs=1
wpa=0
max_num_sta=50
ap_isolate=1
ctrl_interface=/var/run/hostapd
EOF

# Set hostapd to use our config
echo 'DAEMON_CONF="/etc/hostapd/hostapd.conf"' > /etc/default/hostapd

# Update dhcpcd.conf for static IP
log "Updating dhcpcd configuration..."
if ! grep -q "interface $WIFI_INTERFACE" /etc/dhcpcd.conf; then
    cat >> /etc/dhcpcd.conf << EOF

# Knowledge Beacon static IP
interface $WIFI_INTERFACE
    static ip_address=$BEACON_IP/24
    nohook wpa_supplicant
EOF
fi

# Unmask and start hostapd
log "Starting hostapd..."
systemctl unmask hostapd
systemctl start hostapd

# Start dnsmasq
log "Starting dnsmasq..."
systemctl start dnsmasq

log "WiFi Access Point configured!"
echo ""
echo "SSID: $BEACON_SSID"
echo "IP Address: $BEACON_IP"
echo "Channel: $BEACON_CHANNEL"
echo ""
echo "Note: Changes will persist after reboot."
