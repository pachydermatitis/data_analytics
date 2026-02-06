# Knowledge Beacon Hardware Build Guide

This guide covers building the physical Knowledge Beacon device.

## Bill of Materials

### Essential Components

| Component | Specification | Est. Cost |
|-----------|--------------|-----------|
| Raspberry Pi 4 | 4GB RAM recommended | $55 |
| microSD Card | 32GB+ Class 10 | $10 |
| USB Storage | 256GB+ SSD or HDD | $30-50 |
| Power Supply | 5V 3A USB-C | $10 |
| **Total** | | **~$105-125** |

### Recommended Upgrades

| Component | Specification | Est. Cost |
|-----------|--------------|-----------|
| Raspberry Pi 5 | 8GB RAM | $80 |
| NVMe SSD | 512GB-1TB | $50-80 |
| Active Cooler | For sustained load | $10 |
| UPS HAT | Battery backup | $25-40 |

### Outdoor Deployment

| Component | Specification | Est. Cost |
|-----------|--------------|-----------|
| Weatherproof Case | IP65+ rated | $30-50 |
| Solar Panel | 10-20W | $25-40 |
| Battery Pack | 10000-20000mAh | $20-35 |
| Solar Controller | MPPT preferred | $15-25 |
| External Antenna | 5dBi WiFi antenna | $15 |

## Basic Assembly

### Indoor Setup

1. **Prepare the Pi**
   - Insert microSD card
   - Connect USB storage
   - Connect power supply

2. **Initial Configuration**
   - Follow [INSTALL.md](INSTALL.md) for software setup

3. **Placement**
   - Central location for best WiFi coverage
   - Good ventilation (Pi generates heat)
   - Accessible for maintenance

### Recommended Case

For indoor use, any standard Pi case works. Look for:
- Ventilation or fan support
- Access to ports
- Wall-mountable design

## Advanced Builds

### High-Capacity Build

For serving large content libraries:

```
┌──────────────────────────────────────┐
│         Raspberry Pi 5 (8GB)         │
│  ┌────────────┐  ┌────────────────┐  │
│  │ NVMe Base  │  │ Active Cooler  │  │
│  │ (1TB SSD)  │  │    (Fan)       │  │
│  └────────────┘  └────────────────┘  │
│                                      │
│  Power: Official 27W USB-C PSU       │
└──────────────────────────────────────┘
```

**Advantages:**
- Faster content loading (NVMe vs USB)
- More storage capacity
- Better thermal management
- Support for 50+ concurrent users

### Solar-Powered Build

For off-grid deployment:

```
┌─────────────────────────────────────────────┐
│              20W Solar Panel                 │
│                    │                         │
│                    ▼                         │
│         ┌──────────────────┐                │
│         │  MPPT Controller │                │
│         └────────┬─────────┘                │
│                  │                          │
│         ┌───────▼────────┐                  │
│         │  12V Battery   │                  │
│         │  (20Ah LiFePO4)│                  │
│         └───────┬────────┘                  │
│                 │                           │
│         ┌───────▼────────┐                  │
│         │  5V Regulator  │                  │
│         └───────┬────────┘                  │
│                 │                           │
│         ┌───────▼────────┐                  │
│         │  Raspberry Pi  │                  │
│         │  + Storage     │                  │
│         └────────────────┘                  │
└─────────────────────────────────────────────┘
```

**Components:**
- 20W solar panel (monocrystalline)
- MPPT charge controller
- 12V 20Ah LiFePO4 battery
- 5V 3A buck converter
- Weatherproof enclosure

**Runtime Calculation:**
- Pi 4 consumption: ~5W average
- Battery capacity: 12V × 20Ah = 240Wh
- Runtime without sun: ~48 hours
- With 20W panel, 5h sun: Sustainable

### Extended Range Build

For covering larger areas:

```
┌──────────────────────────────────────┐
│         Raspberry Pi 4               │
│                │                     │
│         ┌──────▼──────┐              │
│         │ USB WiFi    │              │
│         │ Adapter     │              │
│         │ (High-Power)│              │
│         └──────┬──────┘              │
│                │                     │
│         ┌──────▼──────┐              │
│         │ External    │              │
│         │ Antenna     │              │
│         │ (9dBi)      │              │
│         └─────────────┘              │
└──────────────────────────────────────┘
```

**Components:**
- USB WiFi adapter with external antenna support
- 9dBi omnidirectional antenna
- RP-SMA extension cable
- Antenna mount

**Note:** Check local regulations for antenna power limits.

## Weatherproof Enclosure

### DIY Enclosure

Materials:
- Waterproof junction box (200x150x100mm)
- Cable glands (PG9 or similar)
- Silicone sealant
- Mounting bracket

Assembly:
1. Drill ventilation holes (covered with mesh)
2. Install cable glands for power and antenna
3. Mount Pi on standoffs inside
4. Seal all openings with silicone
5. Add desiccant packet inside

### Commercial Options

Look for:
- IP65 or IP67 rating
- Operating temperature range
- Internal mounting points
- Cable entry points

## Thermal Management

### Heat Sources

The Pi generates heat from:
- CPU (main source)
- USB controller (when in use)
- WiFi chip

### Cooling Solutions

**Passive (silent):**
- Heatsinks on CPU, RAM, USB controller
- Aluminum case as heatsink
- Adequate ventilation

**Active (for sustained load):**
- 30mm or 40mm fan
- Fan HAT with temperature control
- Case with integrated fan

**Temperature Monitoring:**
```bash
# Check CPU temperature
vcgencmd measure_temp

# Continuous monitoring
watch -n 1 vcgencmd measure_temp
```

Target: Keep under 70°C for longevity.

## Power Considerations

### Power Requirements

| Model | Idle | Load | Peak |
|-------|------|------|------|
| Pi 4 2GB | 3W | 6W | 7.5W |
| Pi 4 4GB | 3.5W | 6.5W | 7.5W |
| Pi 5 | 4W | 8W | 12W |

### Power Supply Selection

- **Pi 4**: 5V 3A minimum (15W)
- **Pi 5**: 5V 5A recommended (27W)

For reliable operation, use official power supplies or high-quality alternatives.

### UPS/Battery Backup

Benefits:
- Graceful shutdown on power loss
- Protection against power fluctuations
- Continued operation during brief outages

Options:
- UPS HAT (e.g., PiJuice, Waveshare)
- USB power bank with pass-through
- 12V UPS with 5V converter

## WiFi Performance

### Built-in WiFi

The Pi's onboard WiFi:
- 2.4GHz and 5GHz (Pi 4/5)
- ~10-15 meter indoor range
- Supports ~20-30 clients

### Improving Range

1. **Positioning**
   - Elevate the beacon
   - Central location
   - Away from metal objects

2. **External Antenna**
   - Requires USB WiFi adapter
   - 5-9 dBi omnidirectional
   - Can double effective range

3. **Multiple APs**
   - For large spaces
   - Same SSID, different channels
   - See [DEPLOY.md](DEPLOY.md)

## Testing Your Build

### Functional Tests

```bash
# Check WiFi AP
sudo systemctl status hostapd

# Check services
sudo systemctl status knowledge-beacon

# Check temperature
vcgencmd measure_temp

# Check memory
free -h

# Check storage
df -h
```

### Load Testing

```bash
# Simulate multiple connections
# (Run from another device)
ab -n 1000 -c 50 http://10.0.0.1/
```

### Range Testing

1. Connect a phone to the beacon
2. Walk away while monitoring signal strength
3. Note the distance where connection drops
4. Repeat in different directions

## Maintenance

### Regular Checks

- **Weekly**: Check temperature, disk space
- **Monthly**: Clean dust, check connections
- **Yearly**: Replace thermal paste, check cables

### Cleaning

1. Power off
2. Open case
3. Use compressed air for dust
4. Check all connections
5. Close and power on

---

Need help? Open an issue on GitHub.
