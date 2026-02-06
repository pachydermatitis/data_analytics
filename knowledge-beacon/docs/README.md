# Knowledge Beacon

**A self-contained, offline-first educational content server that runs on a Raspberry Pi and broadcasts free knowledge to anyone within WiFi range.**

No internet required. No accounts. No tracking. Just free knowledge.

---

## What is Knowledge Beacon?

Knowledge Beacon turns a Raspberry Pi into a portable library that:

- Creates a WiFi hotspot anyone can join
- Serves Wikipedia, ebooks, textbooks, and more
- Works completely offline
- Respects privacy (zero logging, zero tracking)
- Runs indefinitely on low power

When someone connects to the beacon's WiFi, their device automatically opens a portal to browse and download educational content.

## Quick Start

### Hardware Required

- Raspberry Pi 4 (2GB+) or Pi 5
- 32GB+ microSD card (for OS)
- 256GB+ USB drive (for content)
- Power supply
- Optional: Case, solar setup

### Installation

```bash
# Clone the repository
git clone https://github.com/your-org/knowledge-beacon.git
cd knowledge-beacon

# Run the installer (as root)
sudo ./setup/install.sh
```

The installer will:
1. Install all required packages
2. Configure WiFi access point
3. Set up the captive portal
4. Initialize the content database
5. Start all services

After installation, reboot:

```bash
sudo reboot
```

### First Connection

1. On any device, look for WiFi network: **"Free Knowledge Beacon"**
2. Connect (no password needed)
3. Your device should show "Sign in to network" - tap it
4. If not, open any webpage - you'll be redirected
5. Browse, search, and download freely!

## Philosophy

### Why This Exists

Billions of people lack reliable internet access. Knowledge shouldn't require a subscription, an account, or connectivity. The Knowledge Beacon puts free educational resources directly in communities that need them.

### Design Principles

1. **Zero Friction** - Connect and browse instantly. No login, no signup, no barriers.

2. **Privacy First** - We don't track what you read, watch, or download. No logs, no analytics, no surveillance.

3. **Works Offline** - Once set up, the beacon never needs internet again.

4. **Resilient** - Designed to run for months without maintenance.

5. **Open** - All code is open source. All content is public domain or openly licensed.

## Content

### Included Sources

- **Wikipedia** via Kiwix (offline ZIM files)
- **Project Gutenberg** - 70,000+ public domain ebooks
- **OpenStax** - Free, peer-reviewed textbooks
- **Internet Archive** - Public domain media

### Content Categories

- Science (Physics, Chemistry, Biology)
- Mathematics
- Literature (Classics, Poetry, Drama)
- History
- Languages
- Arts & Music
- Technology & Programming
- Health & Wellness
- Kids Corner (age-appropriate content)
- Reference (Encyclopedias, Dictionaries)

### Adding Content

```bash
# Download Wikipedia (mini version, ~2GB)
python /opt/knowledge-beacon/content-sync/download_wikipedia.py --type wikipedia_mini

# Download 100 popular ebooks
python /opt/knowledge-beacon/content-sync/download_gutenberg.py --popular

# Download OpenStax textbooks
python /opt/knowledge-beacon/content-sync/download_openstax.py --subjects math science

# Rebuild the catalog
python /opt/knowledge-beacon/content-sync/build_catalog.py --scan-all
```

See [CONTENT.md](CONTENT.md) for detailed content management.

## Administration

### Admin Dashboard

Access at: `http://10.0.0.1/admin`

The admin panel lets you:
- View connection statistics (anonymous aggregates only)
- Check storage space
- Manage configuration
- Monitor service health

### Setting Admin Password

During installation, you'll set an admin password. To change it later:

```bash
cd /opt/knowledge-beacon
source venv/bin/activate
flask --app web.app set-admin-password
```

## Technical Details

### Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Raspberry Pi                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │
│  │ hostapd  │  │ dnsmasq  │  │      nginx       │  │
│  │ (WiFi AP)│  │(DHCP/DNS)│  │  (reverse proxy) │  │
│  └────┬─────┘  └────┬─────┘  └────────┬─────────┘  │
│       │             │                  │            │
│       └─────────────┴──────────────────┘            │
│                     │                               │
│  ┌──────────────────┴──────────────────────────┐   │
│  │              Flask Application               │   │
│  │  ┌─────────┐ ┌─────────┐ ┌────────────────┐ │   │
│  │  │ Browse  │ │ Search  │ │     Admin      │ │   │
│  │  └────┬────┘ └────┬────┘ └───────┬────────┘ │   │
│  │       └───────────┴──────────────┘          │   │
│  │                   │                         │   │
│  │          ┌────────┴────────┐               │   │
│  │          │  SQLite + FTS5  │               │   │
│  │          └─────────────────┘               │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
│  ┌─────────────────┐  ┌─────────────────────────┐  │
│  │ Kiwix (Wikipedia│  │     Content Files       │  │
│  │   ZIM Server)   │  │  (USB Drive/SD Card)    │  │
│  └─────────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

### Network Configuration

- **SSID**: Free Knowledge Beacon
- **IP Range**: 10.0.0.0/24
- **Gateway**: 10.0.0.1
- **No password** (open network)

### Captive Portal

The beacon intercepts all HTTP requests and redirects to the landing page. This triggers the "Sign in to network" popup on most devices.

### Services

| Service | Port | Description |
|---------|------|-------------|
| Flask App | 5000 | Main web application |
| Nginx | 80 | Reverse proxy |
| Kiwix | 8080 | Wikipedia server |
| Calibre-Web | 8083 | Ebook library |
| dnsmasq | 53 | DNS resolver |

## Deployment

See [DEPLOY.md](DEPLOY.md) for detailed deployment guides, including:

- Indoor placement (libraries, schools)
- Outdoor weatherproof setups
- Solar power configurations
- Multi-beacon networks

## Community

### Contributing

We welcome contributions! See our contribution guidelines.

### Support

- GitHub Issues for bugs and features
- Discussions for questions and ideas

### License

This project is licensed under **AGPL v3**. This ensures:

- Anyone can use and modify the code
- Modifications must be shared under the same license
- The code remains free and open

All content served by the beacon must be:
- Public domain, OR
- Licensed under CC-BY, CC-BY-SA, CC0, or similar

## Acknowledgments

This project builds on amazing open-source tools:

- [Kiwix](https://kiwix.org) - Offline Wikipedia
- [Project Gutenberg](https://gutenberg.org) - Free ebooks
- [OpenStax](https://openstax.org) - Free textbooks
- [Internet Archive](https://archive.org) - Digital library

---

**Knowledge belongs to everyone.**

*Built with love for learners everywhere.*
