# 🛡️ FaceGuard AI

**Automated Face Recognition Alert System for Law Enforcement**

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.8+-green.svg)](https://opencv.org)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Database](https://img.shields.io/badge/Database-SQLite%20%7C%20MySQL%20%7C%20PostgreSQL-orange)](docs/database.md)

FaceGuard AI is a production-grade, AI-powered face recognition and alert system designed for law enforcement and security teams. It monitors public and private camera feeds in real time, identifies persons on a watchlist, and automatically notifies police officers via SMS, email, or webhook when a match is detected.

---

## 🔑 Key Features

| Feature | Description |
|---|---|
| 🤖 **AI Face Recognition** | 128-dim deep metric learning (dlib/face_recognition) |
| 📹 **Multi-Camera Support** | Webcam, RTSP streams, HTTP cameras, unlimited feeds |
| 🚨 **Instant Police Alerts** | SMS (Twilio), Email, REST Webhook |
| 🗄️ **SQL Database** | SQLite (default), MySQL, PostgreSQL — full audit trail |
| 🌐 **Live Web Dashboard** | Flask + MJPEG video feed in browser |
| 🔒 **Threat Levels** | CRITICAL / HIGH / MEDIUM / LOW color-coded priorities |
| 📊 **Evidence Storage** | Auto-saves timestamped face snapshots per detection |
| 🔄 **Hot-Reload Watchlist** | Add persons without restarting the system |
| ⚡ **Alert Cooldowns** | Prevents duplicate notifications for the same person |

---

## 📋 Requirements

- Python 3.10+
- CMake (for building dlib)
- A camera or RTSP stream

### System dependencies (Linux/Ubuntu)

```bash
sudo apt-get update
sudo apt-get install -y cmake build-essential libopenblas-dev liblapack-dev \
  libx11-dev libgtk-3-dev python3-dev
```

### macOS

```bash
brew install cmake
```

---

## 🚀 Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/FaceGuard-AI.git
cd FaceGuard-AI
```

### 2. Create virtual environment and install dependencies

```bash
python -m venv venv
source venv/bin/activate        # Linux/macOS
venv\Scripts\activate           # Windows

pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env with your API keys, email credentials, etc.
```

### 4. Initialize the database

```bash
python -c "from database.db_manager import DatabaseManager; import config; DatabaseManager(config.DATABASE)"
```

### 5. Enroll a wanted person

```bash
python main.py --enroll path/to/photo.jpg \
               --name "John Doe" \
               --threat HIGH \
               --status WANTED \
               --crime "Armed Robbery" \
               --case "CAS-2024-1234"
```

### 6. Start the system

```bash
# Full system (cameras + web dashboard)
python main.py

# With live camera window
python main.py --display

# Web dashboard only
python main.py --web-only
```

Open your browser at **http://localhost:5000** (default password: `admin123` — change in `.env`)

---

## 📁 Project Structure

```
FaceGuard-AI/
├── main.py                    # 🚀 Entry point & main engine
├── config.py                  # ⚙️  All system configuration
├── requirements.txt
├── .env.example               # Template for secrets
│
├── database/
│   ├── schema.sql             # 📊 Full SQL schema (7 tables + views)
│   └── db_manager.py          # 🗄️  Database abstraction layer
│
├── recognition/
│   ├── face_recognizer.py     # 🤖 AI encoding + identification engine
│   └── camera_manager.py      # 📹 Multi-stream camera manager
│
├── alerts/
│   └── alert_system.py        # 🚨 SMS / Email / Webhook dispatcher
│
├── web/
│   ├── app.py                 # 🌐 Flask REST API + dashboard
│   ├── templates/             # HTML templates
│   └── static/                # CSS, JS assets
│
├── utils/
│   └── logger.py              # 📝 Rotating log handler
│
├── known_faces/               # 📂 Input photos for enrollment
├── captured_faces/            # 📸 Auto-saved evidence snapshots
├── models/                    # 🧠 Model weight files
└── logs/                      # 📋 System logs
```

---

## 🗄️ Database Schema

The system uses **7 SQL tables** with automatic indexes and views:

| Table | Purpose |
|---|---|
| `persons` | Watchlisted individuals (wanted, missing, POI) |
| `face_encodings` | 128-dim AI feature vectors per person |
| `cameras` | Registered camera registry |
| `detections` | Every face detection event with evidence path |
| `alerts` | Generated alerts with lifecycle tracking |
| `notifications` | Per-channel delivery log (SMS/email/webhook) |
| `officers` | System users and police officer accounts |

---

## 🚨 Alert Channels

Configure in `.env` or `config.py`:

### SMS via Twilio
```env
TWILIO_ACCOUNT_SID=ACxxx
TWILIO_AUTH_TOKEN=xxx
POLICE_SMS_1=+1234567890
```

### Email (SMTP)
```env
SMTP_HOST=smtp.gmail.com
POLICE_EMAIL_1=dispatch@police.gov
```

### REST Webhook (police dispatch system)
```env
POLICE_WEBHOOK_URL=https://dispatch.police.gov/api/alerts
POLICE_API_KEY=your_key
```

---

## 📹 Camera Configuration

Edit `config.py` to add cameras:

```python
CAMERAS = [
    {
        "id": "CAM_001",
        "name": "Main Entrance",
        "type": "public",
        "source": 0,                          # Webcam
        "enabled": True,
    },
    {
        "id": "CAM_002",
        "name": "Parking Lot CCTV",
        "type": "public",
        "source": "rtsp://192.168.1.100/stream1",  # IP Camera
        "enabled": True,
    },
]
```

---

## 🔒 Security & Privacy

- All face encodings are stored as serialized numpy vectors — not raw images
- HTTPS recommended in production (use nginx reverse proxy)
- Change default admin password immediately
- Evidence snapshots are automatically purged after `evidence_retention_days`
- Never commit `.env` to version control

---

## ⚠️ Legal Notice

This system is intended for **authorized law enforcement and licensed security operations only**. Deployment must comply with applicable privacy laws, including GDPR (EU), PDPA, and local regulations. Unauthorized surveillance is illegal. The authors assume no responsibility for misuse.

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
