#!/bin/bash
#
# Knowledge Beacon - Main Installation Script
# This script sets up a complete Knowledge Beacon on a Raspberry Pi
#
# Usage: sudo ./install.sh
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
BEACON_HOME="/opt/knowledge-beacon"
CONTENT_DIR="/media/usb/content"
BEACON_IP="10.0.0.1"
WIFI_INTERFACE="wlan0"
BEACON_SSID="Free Knowledge Beacon"

# Log file
LOG_FILE="/var/log/knowledge-beacon-install.log"

# Functions
log() {
    echo -e "${GREEN}[INFO]${NC} $1"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [INFO] $1" >> "$LOG_FILE"
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [WARN] $1" >> "$LOG_FILE"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] [ERROR] $1" >> "$LOG_FILE"
}

header() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

# Check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        error "This script must be run as root (use sudo)"
        exit 1
    fi
}

# Check if running on Raspberry Pi
check_platform() {
    if [[ ! -f /proc/device-tree/model ]]; then
        warn "Could not detect Raspberry Pi. Continuing anyway..."
        return
    fi

    MODEL=$(cat /proc/device-tree/model)
    if [[ $MODEL != *"Raspberry"* ]]; then
        warn "This doesn't appear to be a Raspberry Pi. Continuing anyway..."
    else
        log "Detected: $MODEL"
    fi
}

# Update system packages
update_system() {
    header "Updating System Packages"
    apt-get update
    apt-get upgrade -y
    log "System updated"
}

# Install required packages
install_packages() {
    header "Installing Required Packages"

    # Core packages
    apt-get install -y \
        hostapd \
        dnsmasq \
        nginx \
        python3 \
        python3-pip \
        python3-venv \
        sqlite3 \
        git \
        wget \
        curl \
        unzip \
        ufw

    # Python packages will be installed in venv
    log "Core packages installed"
}

# Create directory structure
create_directories() {
    header "Creating Directory Structure"

    # Create main directories
    mkdir -p "$BEACON_HOME"
    mkdir -p "$CONTENT_DIR"
    mkdir -p /var/log/knowledge-beacon

    # Copy project files
    if [[ -d "$(dirname "$0")/.." ]]; then
        cp -r "$(dirname "$0")/.." "$BEACON_HOME/"
    fi

    # Set permissions
    chown -R www-data:www-data "$BEACON_HOME"
    chmod -R 755 "$BEACON_HOME"

    log "Directories created"
}

# Setup Python virtual environment
setup_python() {
    header "Setting Up Python Environment"

    cd "$BEACON_HOME"

    # Create virtual environment
    python3 -m venv venv
    source venv/bin/activate

    # Install Python packages
    pip install --upgrade pip
    pip install flask gunicorn

    # Create requirements.txt
    cat > "$BEACON_HOME/requirements.txt" << EOF
flask>=2.0.0
gunicorn>=20.0.0
EOF

    deactivate
    log "Python environment setup complete"
}

# Initialize database
setup_database() {
    header "Initializing Database"

    mkdir -p "$BEACON_HOME/database"

    # Initialize with schema
    if [[ -f "$BEACON_HOME/database/schema.sql" ]]; then
        sqlite3 "$BEACON_HOME/database/knowledge.db" < "$BEACON_HOME/database/schema.sql"
        log "Database initialized"
    else
        warn "Schema file not found, database not initialized"
    fi

    chown www-data:www-data "$BEACON_HOME/database/knowledge.db"
    chmod 664 "$BEACON_HOME/database/knowledge.db"
}

# Configure network interface
configure_network() {
    header "Configuring Network Interface"

    # Stop services that might interfere
    systemctl stop dhcpcd 2>/dev/null || true
    systemctl stop wpa_supplicant 2>/dev/null || true

    # Configure static IP for wlan0
    cat > /etc/dhcpcd.conf << EOF
# Knowledge Beacon network configuration
interface $WIFI_INTERFACE
    static ip_address=$BEACON_IP/24
    nohook wpa_supplicant
EOF

    # Disable wlan0 power management
    if [[ -f /etc/rc.local ]]; then
        if ! grep -q "iwconfig $WIFI_INTERFACE power off" /etc/rc.local; then
            sed -i '/^exit 0/i iwconfig '"$WIFI_INTERFACE"' power off' /etc/rc.local
        fi
    fi

    log "Network interface configured"
}

# Configure hostapd (WiFi Access Point)
configure_hostapd() {
    header "Configuring WiFi Access Point"

    # Copy configuration
    cp "$BEACON_HOME/config/hostapd.conf" /etc/hostapd/hostapd.conf

    # Update hostapd default config
    echo 'DAEMON_CONF="/etc/hostapd/hostapd.conf"' > /etc/default/hostapd

    # Unmask and enable hostapd
    systemctl unmask hostapd
    systemctl enable hostapd

    log "WiFi Access Point configured"
}

# Configure dnsmasq (DHCP + DNS)
configure_dnsmasq() {
    header "Configuring DHCP and DNS Server"

    # Backup original config
    if [[ -f /etc/dnsmasq.conf ]]; then
        mv /etc/dnsmasq.conf /etc/dnsmasq.conf.backup
    fi

    # Copy our configuration
    cp "$BEACON_HOME/config/dnsmasq.conf" /etc/dnsmasq.conf

    # Enable dnsmasq
    systemctl enable dnsmasq

    log "DHCP and DNS configured"
}

# Configure nginx
configure_nginx() {
    header "Configuring Web Server"

    # Disable default site
    rm -f /etc/nginx/sites-enabled/default

    # Copy our configuration
    cp "$BEACON_HOME/config/nginx.conf" /etc/nginx/nginx.conf

    # Test configuration
    nginx -t

    # Enable nginx
    systemctl enable nginx

    log "Web server configured"
}

# Install systemd services
install_services() {
    header "Installing System Services"

    # Copy service files
    cp "$BEACON_HOME/setup/systemd/"*.service /etc/systemd/system/

    # Reload systemd
    systemctl daemon-reload

    # Enable services
    systemctl enable knowledge-beacon
    systemctl enable knowledge-beacon-kiwix 2>/dev/null || true
    systemctl enable knowledge-beacon-calibre 2>/dev/null || true

    log "System services installed"
}

# Configure IP forwarding and firewall
configure_firewall() {
    header "Configuring Firewall"

    # Enable IP forwarding
    echo 1 > /proc/sys/net/ipv4/ip_forward
    if ! grep -q "net.ipv4.ip_forward=1" /etc/sysctl.conf; then
        echo "net.ipv4.ip_forward=1" >> /etc/sysctl.conf
    fi

    # Configure UFW
    ufw default deny incoming
    ufw default allow outgoing
    ufw allow 80/tcp   # HTTP
    ufw allow 53/tcp   # DNS
    ufw allow 53/udp   # DNS
    ufw allow 67/udp   # DHCP

    # Enable UFW
    ufw --force enable

    log "Firewall configured"
}

# Set admin password
set_admin_password() {
    header "Setting Admin Password"

    echo ""
    echo "Please set an admin password for the Knowledge Beacon dashboard."
    echo "This password will be used to access the admin interface at /admin"
    echo ""

    read -s -p "Enter admin password (min 8 characters): " ADMIN_PASSWORD
    echo ""
    read -s -p "Confirm password: " ADMIN_PASSWORD_CONFIRM
    echo ""

    if [[ "$ADMIN_PASSWORD" != "$ADMIN_PASSWORD_CONFIRM" ]]; then
        error "Passwords do not match. You can set the password later using:"
        echo "  sudo $BEACON_HOME/venv/bin/flask --app web.app set-admin-password"
        return
    fi

    if [[ ${#ADMIN_PASSWORD} -lt 8 ]]; then
        error "Password too short. You can set the password later using:"
        echo "  sudo $BEACON_HOME/venv/bin/flask --app web.app set-admin-password"
        return
    fi

    # Set password using Flask CLI
    cd "$BEACON_HOME"
    source venv/bin/activate
    echo "$ADMIN_PASSWORD" | flask --app web.app set-admin-password || {
        warn "Could not set password automatically"
    }
    deactivate

    log "Admin password set"
}

# Install Kiwix (Wikipedia)
install_kiwix() {
    header "Installing Kiwix (Wikipedia Server)"

    # Download kiwix-serve
    KIWIX_VERSION="3.5.0"
    ARCH=$(uname -m)

    if [[ "$ARCH" == "aarch64" ]]; then
        KIWIX_ARCH="aarch64"
    elif [[ "$ARCH" == "armv7l" ]]; then
        KIWIX_ARCH="armhf"
    else
        KIWIX_ARCH="x86_64"
    fi

    cd /tmp
    wget -q "https://download.kiwix.org/release/kiwix-tools/kiwix-tools_linux-${KIWIX_ARCH}-${KIWIX_VERSION}.tar.gz" -O kiwix.tar.gz || {
        warn "Could not download Kiwix. You can install it manually later."
        return
    }

    tar -xzf kiwix.tar.gz
    mv kiwix-tools_linux-${KIWIX_ARCH}-${KIWIX_VERSION}/kiwix-serve /usr/local/bin/
    rm -rf kiwix*

    # Create ZIM directory
    mkdir -p "$CONTENT_DIR/zim"
    chown www-data:www-data "$CONTENT_DIR/zim"

    log "Kiwix installed"
}

# Create first-run script
create_firstrun() {
    header "Creating First-Run Configuration"

    cat > "$BEACON_HOME/firstrun.sh" << 'EOF'
#!/bin/bash
# First-run setup for Knowledge Beacon

echo "Knowledge Beacon - First Run Setup"
echo ""
echo "The beacon is almost ready! You can now:"
echo ""
echo "1. Download content using the scripts in content-sync/"
echo "2. Access the admin panel at http://10.0.0.1/admin"
echo "3. Connect to WiFi network: Free Knowledge Beacon"
echo ""
echo "For help, see the documentation at:"
echo "/opt/knowledge-beacon/docs/"
echo ""
EOF

    chmod +x "$BEACON_HOME/firstrun.sh"
}

# Print completion message
print_complete() {
    header "Installation Complete!"

    echo ""
    echo "The Knowledge Beacon has been installed successfully!"
    echo ""
    echo "IMPORTANT NEXT STEPS:"
    echo ""
    echo "1. Reboot the system:"
    echo "   sudo reboot"
    echo ""
    echo "2. After reboot, the beacon will create a WiFi network:"
    echo "   SSID: $BEACON_SSID"
    echo "   (No password required)"
    echo ""
    echo "3. Connect to the network and open any webpage"
    echo "   You'll be redirected to the beacon"
    echo ""
    echo "4. Access admin panel at: http://$BEACON_IP/admin"
    echo ""
    echo "5. Download content using scripts in:"
    echo "   $BEACON_HOME/content-sync/"
    echo ""
    echo "DOCUMENTATION:"
    echo "   $BEACON_HOME/docs/README.md"
    echo ""
    echo "LOG FILE:"
    echo "   $LOG_FILE"
    echo ""
}

# Main installation flow
main() {
    header "Knowledge Beacon Installation"

    echo "This script will install and configure the Knowledge Beacon."
    echo "It may take 10-20 minutes depending on your internet connection."
    echo ""
    read -p "Press Enter to continue or Ctrl+C to cancel..."

    # Create log file
    touch "$LOG_FILE"

    check_root
    check_platform
    update_system
    install_packages
    create_directories
    setup_python
    setup_database
    configure_network
    configure_hostapd
    configure_dnsmasq
    configure_nginx
    install_services
    configure_firewall
    install_kiwix
    set_admin_password
    create_firstrun
    print_complete
}

# Run main function
main "$@"
