"""
FaceGuard AI - Configuration Settings
Centralized configuration for the entire system
"""

import os
from pathlib import Path

# ─── Base Paths ─────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
MODELS_DIR = BASE_DIR / "models"
LOGS_DIR = BASE_DIR / "logs"
FACES_DIR = BASE_DIR / "captured_faces"
KNOWN_FACES_DIR = BASE_DIR / "known_faces"

# ─── Database Configuration ──────────────────────────────────────────────────
DATABASE = {
    "type": "sqlite",  # "sqlite" or "mysql" or "postgresql"
    "sqlite": {
        "path": str(BASE_DIR / "faceguard.db"),
    },
    "mysql": {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", 3306)),
        "user": os.getenv("DB_USER", "faceguard_user"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "faceguard_db"),
    },
    "postgresql": {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", 5432)),
        "user": os.getenv("DB_USER", "faceguard_user"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "faceguard_db"),
    },
}

# ─── Camera Configuration ────────────────────────────────────────────────────
CAMERAS = [
    {
        "id": "CAM_001",
        "name": "Main Entrance",
        "type": "public",
        "source": 0,          # 0 = webcam, or RTSP URL e.g. "rtsp://192.168.1.100/stream"
        "location": "Building A - Main Door",
        "fps": 30,
        "resolution": (1280, 720),
        "enabled": True,
    },
    {
        "id": "CAM_002",
        "name": "Parking Lot",
        "type": "public",
        "source": "rtsp://192.168.1.101:554/stream1",
        "location": "North Parking Lot",
        "fps": 15,
        "resolution": (1920, 1080),
        "enabled": False,
    },
    {
        "id": "CAM_003",
        "name": "Server Room",
        "type": "private",
        "source": "rtsp://192.168.1.102:554/stream1",
        "location": "Data Center Level 2",
        "fps": 30,
        "resolution": (1280, 720),
        "enabled": False,
    },
]

# ─── Face Recognition Settings ───────────────────────────────────────────────
RECOGNITION = {
    "model": "hog",              # "hog" (fast) or "cnn" (accurate, needs GPU)
    "tolerance": 0.6,            # Lower = stricter match (0.4-0.6 recommended)
    "min_face_size": 50,         # Minimum pixel size to detect
    "scale_factor": 0.5,         # Resize frame for faster processing
    "process_every_n_frames": 2, # Process every Nth frame for performance
    "confidence_threshold": 0.75, # Minimum confidence to trigger alert
    "unknown_cooldown_seconds": 30, # Prevent spam alerts for same unknown face
}

# ─── Alert Configuration ──────────────────────────────────────────────────────
ALERTS = {
    "police": {
        "enabled": True,
        "method": "sms",         # "sms", "email", "webhook", "all"
        "sms": {
            "provider": "twilio",
            "account_sid": os.getenv("TWILIO_ACCOUNT_SID", ""),
            "auth_token": os.getenv("TWILIO_AUTH_TOKEN", ""),
            "from_number": os.getenv("TWILIO_FROM", "+1234567890"),
            "to_numbers": [
                os.getenv("POLICE_SMS_1", "+0987654321"),
                os.getenv("POLICE_SMS_2", "+1122334455"),
            ],
        },
        "email": {
            "smtp_host": os.getenv("SMTP_HOST", "smtp.gmail.com"),
            "smtp_port": int(os.getenv("SMTP_PORT", 587)),
            "username": os.getenv("SMTP_USER", ""),
            "password": os.getenv("SMTP_PASS", ""),
            "from_email": os.getenv("ALERT_FROM", "faceguard@system.com"),
            "to_emails": [
                os.getenv("POLICE_EMAIL_1", "dispatch@police.gov"),
                os.getenv("POLICE_EMAIL_2", "captain@police.gov"),
            ],
        },
        "webhook": {
            "url": os.getenv("POLICE_WEBHOOK_URL", "https://police.api/alert"),
            "api_key": os.getenv("POLICE_API_KEY", ""),
            "timeout": 10,
        },
    },
    "priority_levels": {
        "CRITICAL": {"color": "#FF0000", "sound": True, "auto_police": True},
        "HIGH":     {"color": "#FF6600", "sound": True, "auto_police": True},
        "MEDIUM":   {"color": "#FFAA00", "sound": False, "auto_police": False},
        "LOW":      {"color": "#FFFF00", "sound": False, "auto_police": False},
    },
    "save_evidence": True,       # Save snapshot when alert triggered
    "evidence_retention_days": 90,
}

# ─── Web Dashboard ────────────────────────────────────────────────────────────
WEB = {
    "host": "0.0.0.0",
    "port": 5000,
    "debug": False,
    "secret_key": os.getenv("FLASK_SECRET", "faceguard-secret-change-in-prod"),
    "admin_password": os.getenv("ADMIN_PASSWORD", "admin123"),  # Change this!
}

# ─── Logging ──────────────────────────────────────────────────────────────────
LOGGING = {
    "level": "INFO",
    "file": str(LOGS_DIR / "faceguard.log"),
    "max_bytes": 10 * 1024 * 1024,  # 10MB
    "backup_count": 5,
    "format": "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
}
