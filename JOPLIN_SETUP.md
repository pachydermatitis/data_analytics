# Joplin Server - Self-Hosted Setup for Unraid

Complete setup guide for running your own Joplin Server on Unraid with Docker Compose.

## What You Get

- **Native Apps**: iOS, Android, macOS, Windows, Linux desktop apps
- **End-to-End Encryption**: All notes encrypted on your device
- **Full Ownership**: Complete control of your data
- **No License Required**: 100% free and open-source (MIT License)
- **Rich Features**: Markdown, attachments, tags, notebooks, to-dos
- **Sync Anywhere**: Access your notes from all your devices

---

## Prerequisites

- Unraid server with Docker support
- Docker Compose plugin installed (or use Docker Compose manually)
- Basic understanding of Docker and Unraid terminal access

---

## Installation Steps

### Step 1: Prepare Files on Unraid

1. **SSH into your Unraid server** or use the terminal in the Unraid web interface

2. **Create a directory for Joplin**:
   ```bash
   mkdir -p /mnt/user/appdata/joplin-server
   cd /mnt/user/appdata/joplin-server
   ```

3. **Copy the configuration files** to this directory:
   - `docker-compose.yml`
   - `.env.example`

4. **Create your environment file**:
   ```bash
   cp .env.example .env
   nano .env
   ```

### Step 2: Configure Your Environment

Edit the `.env` file and update these **critical settings**:

```bash
# Your Unraid server IP address and port
APP_BASE_URL=http://YOUR_UNRAID_IP:22300

# Port (change if 22300 is already in use)
JOPLIN_PORT=22300

# IMPORTANT: Change this password!
POSTGRES_PASSWORD=your-secure-password-here
```

**Important Notes:**
- Replace `YOUR_UNRAID_IP` with your actual Unraid server IP (e.g., `192.168.1.100`)
- Choose a **strong password** for `POSTGRES_PASSWORD`
- If you want email notifications (password resets), configure the `MAILER_*` settings
- If you plan to access Joplin from outside your network, set `APP_BASE_URL` to your domain (e.g., `https://joplin.yourdomain.com`)

### Step 3: Deploy with Docker Compose

#### Option A: Using Unraid Terminal

```bash
cd /mnt/user/appdata/joplin-server
docker-compose up -d
```

#### Option B: Using Docker Compose Plugin

1. In Unraid web interface, go to **Docker** tab
2. Click **"Add Container"**
3. Look for **"Compose"** option (if you have the plugin installed)
4. Paste the contents of your `docker-compose.yml`
5. Configure environment variables from your `.env` file
6. Click **Apply**

### Step 4: Verify Installation

1. **Check container status**:
   ```bash
   docker ps
   ```
   You should see `joplin-server` and `joplin-postgres` running

2. **Check logs**:
   ```bash
   docker logs joplin-server
   ```
   Look for "Server started" message

3. **Test the web interface**:
   Open your browser and go to: `http://YOUR_UNRAID_IP:22300`

   You should see the Joplin Server welcome page

### Step 5: Create Admin Account

1. Navigate to `http://YOUR_UNRAID_IP:22300`
2. Click **"Sign up"**
3. Create your admin account:
   - **Email**: Your email address
   - **Password**: Strong password
   - **Full Name**: Your name

**IMPORTANT**: The first account created becomes the admin!

---

## Configure Native Apps

### Desktop Apps (Mac/Windows/Linux)

1. **Download Joplin Desktop App**:
   - Mac: https://github.com/laurent22/joplin/releases
   - Windows: https://github.com/laurent22/joplin/releases
   - Linux: AppImage, Snap, or Flatpak available

2. **Configure Sync**:
   - Open Joplin desktop app
   - Go to **Tools** → **Options** → **Synchronisation**
   - Set **Synchronisation target**: `Joplin Server`
   - **Joplin Server URL**: `http://YOUR_UNRAID_IP:22300`
   - **Joplin Server email**: Your account email
   - **Joplin Server password**: Your account password
   - Click **Check synchronisation configuration** to test
   - Click **Synchronise** to start syncing

### Mobile Apps (iOS/Android)

1. **Download Joplin Mobile App**:
   - iOS: https://apps.apple.com/app/joplin/id1315599797
   - Android: https://play.google.com/store/apps/details?id=net.cozic.joplin

2. **Configure Sync**:
   - Open Joplin mobile app
   - Tap **☰** menu → **Configuration** → **Synchronisation**
   - Set **Synchronisation target**: `Joplin Server`
   - **Joplin Server URL**: `http://YOUR_UNRAID_IP:22300`
   - **Joplin Server email**: Your account email
   - **Joplin Server password**: Your account password
   - Tap **Check synchronisation configuration**
   - Tap **Synchronise** to start syncing

---

## Optional: Enable End-to-End Encryption

Joplin supports **End-to-End Encryption (E2EE)** which encrypts all your notes before they sync to the server.

### Enable E2EE:

1. In any Joplin app, go to **Tools** → **Options** → **Encryption**
2. Click **Enable encryption**
3. Set a **Master password** (store this safely!)
4. All your data will now be encrypted

**Important**: Enable E2EE on **one device first**, then sync other devices. Other devices will prompt for the master password.

---

## Optional: Reverse Proxy & 2FA

If you want to access Joplin from outside your home network:

### Using Nginx Proxy Manager (Recommended for Unraid)

1. **Install Nginx Proxy Manager** on Unraid (if not already installed)

2. **Add Proxy Host**:
   - Domain: `joplin.yourdomain.com`
   - Scheme: `http`
   - Forward Hostname/IP: `joplin-server` (container name) or your Unraid IP
   - Forward Port: `22300`
   - Enable **Websockets Support**
   - Request SSL certificate (Let's Encrypt)

3. **Enable 2FA** (Optional):
   - Use Authelia, Authentik, or your reverse proxy's authentication
   - Add authentication middleware before proxying to Joplin

4. **Update .env file**:
   ```bash
   APP_BASE_URL=https://joplin.yourdomain.com
   ```

5. **Restart containers**:
   ```bash
   cd /mnt/user/appdata/joplin-server
   docker-compose down
   docker-compose up -d
   ```

---

## Backup Your Data

Your data is stored in Docker volumes. To backup:

```bash
# Stop containers
cd /mnt/user/appdata/joplin-server
docker-compose down

# Backup database
docker run --rm -v joplin-db-data:/data -v /mnt/user/backups:/backup alpine tar czf /backup/joplin-db-backup-$(date +%Y%m%d).tar.gz -C /data .

# Backup files
docker run --rm -v joplin-data:/data -v /mnt/user/backups:/backup alpine tar czf /backup/joplin-files-backup-$(date +%Y%m%d).tar.gz -C /data .

# Start containers again
docker-compose up -d
```

**Recommended**: Set up automatic backups using Unraid's CA Backup plugin or a cron job.

---

## Maintenance

### Update Joplin Server

```bash
cd /mnt/user/appdata/joplin-server
docker-compose pull
docker-compose up -d
```

### View Logs

```bash
# Joplin Server logs
docker logs -f joplin-server

# Database logs
docker logs -f joplin-postgres
```

### Restart Containers

```bash
cd /mnt/user/appdata/joplin-server
docker-compose restart
```

---

## Troubleshooting

### Can't connect to server from apps

- Verify `APP_BASE_URL` in `.env` matches the URL you're using in apps
- Check firewall rules on Unraid
- Ensure port 22300 is accessible from your network
- Test: `curl http://YOUR_UNRAID_IP:22300/api/ping`

### Database connection errors

- Check database logs: `docker logs joplin-postgres`
- Verify `POSTGRES_PASSWORD` matches in `.env`
- Ensure database container is healthy: `docker ps`

### Sync issues

- Check synchronization logs in Joplin app
- Verify credentials are correct
- Click "Check synchronisation configuration" to test connection
- Check server logs: `docker logs joplin-server`

### Container won't start

- Check logs: `docker logs joplin-server`
- Verify all environment variables are set in `.env`
- Check port conflicts: `netstat -tulpn | grep 22300`

---

## Resources

- **Joplin Official Website**: https://joplinapp.org/
- **Joplin Server Documentation**: https://github.com/laurent22/joplin/tree/dev/packages/server
- **Docker Hub**: https://hub.docker.com/r/joplin/server
- **Joplin Forum**: https://discourse.joplinapp.org/
- **GitHub Releases**: https://github.com/laurent22/joplin/releases

---

## Support

If you encounter issues:

1. Check the **Troubleshooting** section above
2. Review logs: `docker logs joplin-server`
3. Visit the Joplin Forum: https://discourse.joplinapp.org/
4. Check GitHub Issues: https://github.com/laurent22/joplin/issues

---

## License

Joplin is licensed under the **MIT License** - you own this completely, no fees or subscriptions required.

This setup guide is provided as-is for your convenience.
