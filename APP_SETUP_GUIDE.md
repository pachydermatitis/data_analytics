# Joplin Native Apps - Quick Setup Guide

This guide shows you how to download and configure Joplin's native apps on all your devices.

---

## Download Links

### Desktop Apps (Mac/Windows/Linux)

**macOS**:
- Download from: https://github.com/laurent22/joplin/releases/latest
- Look for: `Joplin-X.X.X.dmg`
- Install like any Mac app

**Windows**:
- Download from: https://github.com/laurent22/joplin/releases/latest
- Look for: `Joplin-Setup-X.X.X.exe`
- Run installer

**Linux**:
- **AppImage** (recommended): https://github.com/laurent22/joplin/releases/latest
- **Snap**: `snap install joplin-desktop`
- **Flatpak**: `flatpak install flathub net.cozic.joplin_desktop`

### Mobile Apps

**iOS**:
- App Store: https://apps.apple.com/app/joplin/id1315599797
- Or search "Joplin" in App Store

**Android**:
- Google Play: https://play.google.com/store/apps/details?id=net.cozic.joplin
- F-Droid: https://f-droid.org/packages/net.cozic.joplin/
- Or search "Joplin" in Play Store

---

## Desktop App Configuration (Mac/Windows/Linux)

### Step 1: Open Joplin Desktop App

Launch Joplin after installation.

### Step 2: Configure Sync

1. Go to **Tools** → **Options** (or **Preferences** on Mac)
2. Click **Synchronisation** tab
3. Configure the following:

   **Synchronisation target**: Select `Joplin Server`

   **Joplin Server URL**: `http://YOUR_UNRAID_IP:22300`
   - Replace `YOUR_UNRAID_IP` with your actual Unraid server IP
   - Example: `http://192.168.1.100:22300`

   **Joplin Server email**: Your account email

   **Joplin Server password**: Your account password

4. Click **Check synchronisation configuration** to test
   - You should see: "Success! Synchronisation configuration appears to be correct."

5. Click **Apply** to save settings

6. Click **Synchronise** button (top toolbar) to start syncing

---

## Mobile App Configuration (iOS/Android)

### Step 1: Open Joplin Mobile App

Launch Joplin after installation.

### Step 2: Configure Sync

1. Tap **☰** (hamburger menu) in top-left
2. Tap **Configuration**
3. Tap **Synchronisation**
4. Configure the following:

   **Synchronisation target**: Tap and select `Joplin Server`

   **Joplin Server URL**: `http://YOUR_UNRAID_IP:22300`
   - Replace `YOUR_UNRAID_IP` with your actual Unraid server IP
   - Example: `http://192.168.1.100:22300`

   **Joplin Server email**: Your account email

   **Joplin Server password**: Your account password

5. Tap **Check synchronisation configuration** to test
   - You should see: "Configuration OK"

6. Go back to main screen
7. Pull down to sync (or tap sync button)

---

## Enable End-to-End Encryption (Optional but Recommended)

E2EE encrypts all your notes **before** they're sent to the server. Even if someone gains access to your server, they can't read your notes without your master password.

### Enable on Desktop:

1. Go to **Tools** → **Options** → **Encryption**
2. Click **Enable encryption**
3. Enter a **Master password**
   - **IMPORTANT**: Store this password safely!
   - If you lose it, you cannot decrypt your notes
4. Click **Apply**
5. Wait for encryption to complete (may take a while for large notebooks)

### Enable on Mobile (After Desktop):

1. Sync your mobile device
2. You'll be prompted: "Some items cannot be decrypted"
3. Tap **Options** → **Encryption**
4. Enter the **same master password** you used on desktop
5. Notes will decrypt automatically

**Important**: Always enable E2EE on **one device first** (preferably desktop), then sync other devices.

---

## Quick Tips

### Desktop Shortcuts

- **Sync**: `Ctrl+S` (Windows/Linux) or `Cmd+S` (Mac)
- **New Note**: `Ctrl+N` or `Cmd+N`
- **New To-Do**: `Ctrl+T` or `Cmd+T`
- **Search**: `Ctrl+F` or `Cmd+F`

### Mobile Tips

- **Pull down to sync** (like refreshing email)
- **Long-press a note** for more options
- **Swipe right** on note for quick actions
- **Use tags** to organize notes across notebooks

### Best Practices

1. **Sync regularly** on all devices
2. **Enable E2EE** for privacy
3. **Use tags** for cross-notebook organization
4. **Backup your server** regularly (see JOPLIN_SETUP.md)
5. **Keep apps updated** for latest features

---

## Troubleshooting

### "Cannot connect to server"

- Verify server URL is correct (should be `http://YOUR_UNRAID_IP:22300`)
- Check that your device is on the same network as Unraid
- Ping server from terminal: `ping YOUR_UNRAID_IP`
- Test server URL in browser: `http://YOUR_UNRAID_IP:22300`

### "Invalid email or password"

- Double-check credentials
- Try resetting password on server web interface
- Make sure you created an account first

### "Sync conflict"

- Joplin will create duplicate notes if there are conflicts
- Review both versions and delete the unwanted one
- This usually happens when editing the same note on multiple devices while offline

### "Some items cannot be decrypted"

- You need to enter your E2EE master password
- Go to Encryption settings and enter the password
- Make sure you're using the same password across all devices

---

## Access from Outside Your Home Network (Advanced)

If you want to access your notes when away from home:

1. Set up **Nginx Proxy Manager** or similar reverse proxy on Unraid
2. Configure **domain** (e.g., `joplin.yourdomain.com`)
3. Enable **SSL certificate** (Let's Encrypt)
4. Update `APP_BASE_URL` in server `.env` file
5. Update URL in all apps to `https://joplin.yourdomain.com`

See **JOPLIN_SETUP.md** for detailed instructions.

---

## Support Resources

- **Official Documentation**: https://joplinapp.org/help/
- **Forum**: https://discourse.joplinapp.org/
- **GitHub**: https://github.com/laurent22/joplin
- **FAQ**: https://joplinapp.org/faq/

---

Enjoy your self-hosted, fully encrypted note-taking system!
