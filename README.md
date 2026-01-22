# Dog Check-in App 🐕

A self-hosted safety monitoring system. It detects if a specific phone is present on your home Wi-Fi network. If the device is missing for extended periods (24h/36h), it sends email alerts to trusted contacts.

<p align="center">
  <img src="assets/app_frontend.png" alt="Application Screenshot" width="450"/>
  <br>
    <em>App Frontend</em>
</p>

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11-blue)
![Docker](https://img.shields.io/badge/docker-compose-blue)

## Architecture

This app uses a **Hybrid Architecture** to overcome WSL networking isolation:

1.  **Docker Containers (Frontend & Backend):**
    *   **Web Dashboard:** React + Vite (protected by Basic Auth).
    *   **API:** Flask.
    *   **Database:** PostgreSQL.
2.  **Host Services (WSL):**
    *   **Scanner:** Runs natively on WSL to execute `arp -a` against the Windows host. This allows it to see devices connected to the Windows Wi-Fi, which Docker containers usually cannot see.
    *   **Alerter:** Background worker that checks the DB and sends emails.

## Key Features

*   **Service Disablement:** The monitoring service can be easily **disabled from the frontend dashboard** to prevent false alerts (e.g., when you are on vacation).
*   **Remote Access via Tailscale:** By running Tailscale on your Windows host, you can **access the web dashboard from any device** (including your phone) regardless of your physical location.

## Prerequisites

*   **OS:** Windows 10/11 with WSL2 (Ubuntu recommended).
*   **Docker:** Docker Desktop for Windows installed.
*   **Python:** Python 3.11+ installed inside your WSL environment.

## Installation

### 1. Clone & Configure
```bash
git clone https://github.com/AnandJha123456789/dog-checkin-app.git
cd dog-checkin-app

# Create environment file
cp .env.example .env
```
*Edit `.env` and fill in your Database credentials, SMTP (Gmail) settings, and Frontend password.*

### 2. Setup Python Environment (Backend)
The host scripts need a local Python environment to run outside of Docker.
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd ..
```

### 3. Configure Systemd Services
To keep the Scanner and Alerter running in the background (even if Docker restarts), set up systemd services in WSL.

**1. Verify paths:**
Check `backend/start_scanner.sh` and `backend/start_alerter.sh`. Ensure they are executable:
```bash
chmod +x backend/start_scanner.sh backend/start_alerter.sh
```

**2. Create Scanner Service:**
`sudo nano /etc/systemd/system/dog_checkin_scanner.service`
*Paste the following (Update `User` and `WorkingDirectory` to match your paths):*
```ini
[Unit]
Description=Dog Check-in Network Scanner
After=network.target

[Service]
User=your_wsl_username
Group=your_wsl_group
Type=simple
Restart=always
RestartSec=10
ExecStart=/home/your_wsl_username/path/to/dog-checkin-app/backend/start_scanner.sh

[Install]
WantedBy=default.target
```

**3. Create Alerter Service:**
`sudo nano /etc/systemd/system/dog_checkin_alerter.service`
```ini
[Unit]
Description=Dog Check-in Alerter Service
After=network.target

[Service]
User=your_wsl_username
Group=your_wsl_group
Type=simple
Restart=always
RestartSec=10
ExecStart=/home/your_wsl_username/path/to/dog-checkin-app/backend/start_alerter.sh

[Install]
WantedBy=default.target
```

**4. Enable:**
```bash
sudo systemctl daemon-reload
```

### 4. Run the Setup Script
This script generates the Basic Auth secrets, creates necessary folders, and builds the Docker containers.
```bash
chmod +x setup.sh
./setup.sh
```

## Usage

1.  Open your browser to `http://localhost`.
2.  Log in with the `FRONTEND_USER` and `FRONTEND_PASSWORD` you set in `.env`.
3.  **Configure MAC Address:**
    *   Find your phone's Wi-Fi MAC address (Settings -> About Phone -> Status).
    *   Enter it in the Dashboard Configuration section.
    *   *Note: Ensure your phone is not using "Private Wi-Fi Address" / MAC Randomization for your home network, or the MAC will change.*
4.  **Test:**
    *   Click "Trigger Scan".
    *   Wait ~10 seconds.
    *   Refresh to see if your device status updates to "Found".

## Troubleshooting

*   **"Ping Failed" status:**
    The scanner found the MAC in the ARP table but couldn't ping the IP. This often happens if the phone is in deep sleep. The app attempts to "wake" the ARP cache automatically.
*   **Docker Permission Errors:**
    If the backend crashes regarding the `trigger` folder, run `chmod 777 trigger/` in the project root.
*   **Email fail:**
    If using Gmail, ensure you are using an **App Password**, not your login password.

## License
[MIT License](LICENSE)