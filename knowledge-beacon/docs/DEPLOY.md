# Knowledge Beacon Deployment Guide

This guide covers deploying Knowledge Beacons in real-world settings.

## Deployment Planning

### Site Assessment

Before deploying, consider:

1. **Coverage Area**
   - How large is the space?
   - Are there obstacles (walls, floors)?
   - Indoor or outdoor?

2. **User Capacity**
   - Expected number of users?
   - Peak usage times?
   - Types of devices?

3. **Infrastructure**
   - Power availability?
   - Security of location?
   - Maintenance access?

4. **Content Needs**
   - Languages needed?
   - Subject areas?
   - Age groups?

### Legal Considerations

Check local regulations regarding:

- **Radio emissions**: WiFi power limits
- **Public WiFi**: Open network requirements
- **Content**: Copyright, age restrictions
- **Privacy**: Data protection laws
- **Signage**: Disclosure requirements

Most jurisdictions allow open WiFi networks, but verify locally.

## Indoor Deployments

### Schools & Libraries

**Ideal placement:**
- Central common area
- Library reading room
- Computer lab
- Near electrical outlet

**Configuration:**
- WiFi channel: Survey existing networks first
- Content: Age-appropriate, curriculum-aligned
- Access: During open hours

**Security:**
- Physical lock or secure cabinet
- Admin password protection
- No internet bridging

### Community Centers

**Considerations:**
- Multiple rooms may need multiple beacons
- Diverse user base (all ages)
- Varied technical literacy

**Setup:**
- Clear signage ("Free Knowledge - Connect to WiFi")
- Simple instructions posted nearby
- Staff training for basic troubleshooting

### Healthcare Facilities

**Waiting rooms:**
- Entertainment and education
- Health information access
- No tracking (HIPAA compatible)

**Content focus:**
- Health and wellness
- General reading
- Kids content for pediatrics

## Outdoor Deployments

### Public Spaces

**Parks & Plazas:**
- Weatherproof enclosure essential
- Solar power recommended
- Vandal-resistant mounting

**Mounting options:**
- Light pole attachment
- Dedicated post
- Under shelter/awning
- Inside locked box

### Remote Locations

**Off-grid requirements:**
- Solar + battery power
- Weatherproofing (IP65+)
- Temperature tolerance
- Remote monitoring (optional)

**Power calculation:**
```
Beacon consumption: ~5W continuous
Daily usage: 5W × 24h = 120Wh

Solar panel sizing:
- 5 hours peak sun → 120Wh ÷ 5h = 24W minimum
- With efficiency losses → 30-40W recommended

Battery sizing:
- 2 days autonomy → 240Wh
- With DoD limit (80%) → 300Wh
- 12V system → 25Ah battery
```

## Multi-Beacon Networks

### Coverage Expansion

For large spaces, deploy multiple beacons:

```
┌────────────────────────────────────────────┐
│                  Building                   │
│                                             │
│   ┌──────┐           ┌──────┐              │
│   │Beacon│           │Beacon│              │
│   │  #1  │           │  #2  │              │
│   │Ch. 1 │           │Ch. 6 │              │
│   └──────┘           └──────┘              │
│                                             │
│            ┌──────┐                         │
│            │Beacon│                         │
│            │  #3  │                         │
│            │Ch. 11│                         │
│            └──────┘                         │
│                                             │
└────────────────────────────────────────────┘
```

### Channel Planning

Avoid interference by using non-overlapping channels:

**2.4 GHz (indoor):**
- Channels 1, 6, 11 (US)
- Channels 1, 5, 9, 13 (EU)

**5 GHz (if using external adapter):**
- More channels available
- Shorter range, faster speeds

### Configuration

Each beacon operates independently with:
- Same SSID: "Free Knowledge Beacon"
- Different IP (optional, or same with DHCP)
- Different WiFi channel
- Same content (or distributed)

## Special Deployments

### Mobile Deployments

**Vehicle-based:**
- Library vans, bookmobiles
- Emergency response vehicles
- Mobile classrooms

**Setup:**
- 12V power from vehicle
- Automatic startup on ignition
- Compact, secured mounting

### Event Deployments

**Temporary setups:**
- Festivals, fairs, conferences
- Pop-up libraries
- Disaster relief

**Considerations:**
- Quick setup/teardown
- Battery backup for power interruptions
- Higher capacity for crowds
- Signage and promotion

### Challenging Environments

**High temperature:**
- Active cooling
- Shade/shelter
- Temperature monitoring

**High humidity:**
- Sealed enclosure
- Desiccant packets
- Conformal coating on electronics

**Dusty environments:**
- Filtered ventilation
- Sealed enclosure
- Regular cleaning schedule

## Content Strategy

### Localizing Content

Customize content for your audience:

```bash
# Download local language Wikipedia
python download_wikipedia.py --language es
python download_wikipedia.py --language sw

# Focus on relevant subjects
python download_gutenberg.py --subjects "Agriculture" "Health" --count 200
```

### Content Refresh

Establish a content update schedule:

- **Monthly**: Wikipedia updates
- **Quarterly**: Review and add new content
- **Annually**: Major content audit

### Content Curation

For specific audiences, create curated collections:

1. Create a list of specific titles
2. Download using IDs
3. Add category tags in database
4. Feature on landing page

## Monitoring & Maintenance

### Health Checks

Regular monitoring checklist:

- [ ] WiFi broadcasting correctly
- [ ] Web interface accessible
- [ ] Services running
- [ ] Storage not full
- [ ] Temperature within range
- [ ] Physical security intact

### Remote Monitoring (Optional)

For beacons with occasional internet:

```bash
# Simple heartbeat script
#!/bin/bash
curl -s "https://your-monitoring-server/beacon/heartbeat?id=beacon-001&temp=$(vcgencmd measure_temp)"
```

### Maintenance Schedule

| Task | Frequency | Notes |
|------|-----------|-------|
| Visual inspection | Weekly | Physical condition |
| Log review | Weekly | Errors, issues |
| Temperature check | Weekly | Thermal management |
| Storage check | Monthly | Disk usage |
| Content update | Monthly | Wikipedia refresh |
| Security check | Monthly | Admin password, updates |
| Deep clean | Quarterly | Dust, connections |
| Full audit | Annually | Replace worn parts |

## Troubleshooting in the Field

### Common Issues

**Beacon not visible:**
1. Check power (LED indicators)
2. Check hostapd service
3. Restart beacon

**Can't access portal:**
1. Check IP address (should get 10.0.0.x)
2. Try direct URL: http://10.0.0.1
3. Check nginx service

**Slow performance:**
1. Check temperature (throttling?)
2. Check storage (full?)
3. Check concurrent connections

### Emergency Recovery

If the beacon becomes unresponsive:

1. **Power cycle**: Unplug, wait 30 seconds, replug
2. **Safe mode**: Connect keyboard/monitor, boot to recovery
3. **Reflash**: Restore from backup image

### Creating Backup Images

```bash
# On another Linux system with SD card reader
sudo dd if=/dev/sdX of=beacon-backup.img bs=4M status=progress
```

## Community Engagement

### Launching a Beacon

1. **Announce**: Local media, community boards
2. **Signage**: Clear, welcoming signs
3. **Instructions**: Simple connect guide
4. **Feedback**: Way to report issues

### Gathering Feedback

Without tracking users:

- Guestbook on landing page (optional submission)
- Physical comment box nearby
- Community meetings
- Usage statistics (anonymous aggregates only)

### Building Community

- Partner with local organizations
- Train community members
- Share the knowledge (documentation, training)
- Connect with other beacon operators

## Success Metrics

Measure impact without tracking individuals:

- **Connection counts**: How many devices connected
- **Popular content**: What categories are accessed
- **Uptime**: How reliable is the beacon
- **Community feedback**: Qualitative responses

Remember: Success is measured in knowledge shared, not data collected.

---

Questions? Open an issue on GitHub.
