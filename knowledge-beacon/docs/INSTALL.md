# Knowledge Beacon Installation Guide

This guide walks you through installing Knowledge Beacon on a Raspberry Pi.

## Prerequisites

### Hardware

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| Raspberry Pi | Pi 4 (2GB) | Pi 4/5 (4GB+) |
| microSD Card | 32GB | 64GB Class 10 |
| USB Storage | 128GB | 256GB-1TB SSD |
| Power Supply | 3A USB-C | Official Pi PSU |

### Software

- Raspberry Pi OS Lite (64-bit recommended)
- Internet connection (for initial setup only)

## Step 1: Prepare the Raspberry Pi

### Flash the OS

1. Download [Raspberry Pi Imager](https://www.raspberrypi.com/software/)
2. Choose "Raspberry Pi OS Lite (64-bit)"
3. Click the gear icon for advanced options:
   - Set hostname: `beacon`
   - Enable SSH
   - Set username/password
   - Configure WiFi (for initial setup)
4. Flash to SD card

### First Boot

```bash
# SSH into the Pi
ssh pi@beacon.local

# Update the system
sudo apt update && sudo apt upgrade -y
```

## Step 2: Install Knowledge Beacon

### Download

```bash
# Clone the repository
cd /tmp
git clone https://github.com/your-org/knowledge-beacon.git

# Or download a release
wget https://github.com/your-org/knowledge-beacon/releases/latest/download/knowledge-beacon.tar.gz
tar -xzf knowledge-beacon.tar.gz
```

### Run Installer

```bash
cd knowledge-beacon
sudo ./setup/install.sh
```

The installer will prompt for:
- Admin password (for the dashboard)

Installation takes 10-20 minutes.

### What the Installer Does

1. **Updates system packages**
2. **Installs dependencies**: nginx, hostapd, dnsmasq, python3
3. **Configures networking**:
   - Static IP (10.0.0.1)
   - WiFi access point
   - DHCP server
4. **Sets up captive portal**:
   - DNS redirection
   - HTTP interception
5. **Installs web application**:
   - Flask app with Gunicorn
   - SQLite database
6. **Installs content servers**:
   - Kiwix (for Wikipedia)
7. **Configures services**:
   - Systemd units for auto-start
   - Firewall rules

## Step 3: Prepare Storage

### USB Drive Setup

```bash
# Identify the USB drive
lsblk

# Format if needed (CAREFUL - this erases data)
sudo mkfs.ext4 /dev/sda1

# Create mount point
sudo mkdir -p /media/usb

# Mount
sudo mount /dev/sda1 /media/usb

# Add to fstab for auto-mount
echo '/dev/sda1 /media/usb ext4 defaults,nofail 0 2' | sudo tee -a /etc/fstab

# Create content directories
sudo mkdir -p /media/usb/content/{books,textbooks,zim,media}
sudo chown -R www-data:www-data /media/usb/content
```

## Step 4: Download Content

### Wikipedia (via Kiwix)

```bash
# Mini version (~2GB, most common articles)
python /opt/knowledge-beacon/content-sync/download_wikipedia.py --type wikipedia_mini

# Full version without images (~15GB)
python /opt/knowledge-beacon/content-sync/download_wikipedia.py --type wikipedia_nopic

# Full version with images (~90GB)
python /opt/knowledge-beacon/content-sync/download_wikipedia.py --type wikipedia
```

### Ebooks (Project Gutenberg)

```bash
# Download 100 popular classics
python /opt/knowledge-beacon/content-sync/download_gutenberg.py --popular

# Download by subject
python /opt/knowledge-beacon/content-sync/download_gutenberg.py --subjects "Science Fiction" --count 50
```

### Textbooks (OpenStax)

```bash
# Download math and science textbooks
python /opt/knowledge-beacon/content-sync/download_openstax.py --subjects math science

# Download all textbooks
python /opt/knowledge-beacon/content-sync/download_openstax.py --all
```

### Build the Catalog

After downloading content:

```bash
python /opt/knowledge-beacon/content-sync/build_catalog.py --scan-all --rebuild-fts
```

## Step 5: Reboot and Test

```bash
sudo reboot
```

After reboot:

1. Look for WiFi network "Free Knowledge Beacon"
2. Connect (no password)
3. Open any webpage or wait for captive portal prompt
4. You should see the Knowledge Beacon landing page

## Step 6: Verify Services

```bash
# Check all services
sudo systemctl status knowledge-beacon
sudo systemctl status knowledge-beacon-kiwix
sudo systemctl status hostapd
sudo systemctl status dnsmasq
sudo systemctl status nginx
```

## Troubleshooting

### WiFi Not Broadcasting

```bash
# Check hostapd status
sudo systemctl status hostapd

# View logs
sudo journalctl -u hostapd -n 50

# Common fixes:
# 1. Ensure WiFi country is set
sudo raspi-config  # Localization > WLAN Country

# 2. Check interface
ip link show wlan0
```

### Can't Connect to Portal

```bash
# Check dnsmasq
sudo systemctl status dnsmasq
sudo journalctl -u dnsmasq -n 50

# Test DNS resolution
dig @10.0.0.1 google.com
```

### Web App Not Loading

```bash
# Check Flask app
sudo systemctl status knowledge-beacon
sudo journalctl -u knowledge-beacon -n 50

# Check nginx
sudo systemctl status nginx
sudo nginx -t
```

### Database Errors

```bash
# Reinitialize database
cd /opt/knowledge-beacon
source venv/bin/activate
flask --app web.app init-db
```

## Uninstallation

To remove Knowledge Beacon:

```bash
# Stop services
sudo systemctl stop knowledge-beacon knowledge-beacon-kiwix
sudo systemctl disable knowledge-beacon knowledge-beacon-kiwix

# Remove files
sudo rm -rf /opt/knowledge-beacon
sudo rm /etc/systemd/system/knowledge-beacon*.service

# Restore network config
sudo mv /etc/dnsmasq.conf.backup /etc/dnsmasq.conf
sudo systemctl enable dhcpcd
sudo systemctl start dhcpcd
```

## Next Steps

- [CONTENT.md](CONTENT.md) - Content management guide
- [DEPLOY.md](DEPLOY.md) - Deployment strategies
- [BUILD.md](BUILD.md) - Hardware build guide

---

Need help? Open an issue on GitHub.
