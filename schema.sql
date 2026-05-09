-- ============================================================
--  FaceGuard AI — Complete Database Schema
--  Supports SQLite, MySQL, PostgreSQL
-- ============================================================

-- ─── Watchlist Persons ────────────────────────────────────────
CREATE TABLE IF NOT EXISTS persons (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id       VARCHAR(50)  UNIQUE NOT NULL,      -- e.g. "WL-2024-0001"
    full_name       VARCHAR(150) NOT NULL,
    alias           VARCHAR(150),
    date_of_birth   DATE,
    nationality     VARCHAR(80),
    gender          VARCHAR(20),
    threat_level    VARCHAR(20)  NOT NULL DEFAULT 'MEDIUM',
                                -- CRITICAL | HIGH | MEDIUM | LOW
    status          VARCHAR(30)  NOT NULL DEFAULT 'WANTED',
                                -- WANTED | MISSING | PERSON_OF_INTEREST | CLEARED
    crime_category  VARCHAR(100),
    description     TEXT,
    case_number     VARCHAR(80),
    issuing_agency  VARCHAR(150),
    issued_date     DATETIME,
    expiry_date     DATETIME,
    is_active       BOOLEAN      NOT NULL DEFAULT 1,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ─── Face Encodings (AI Feature Vectors) ─────────────────────
CREATE TABLE IF NOT EXISTS face_encodings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    person_id       INTEGER      NOT NULL REFERENCES persons(id) ON DELETE CASCADE,
    encoding_data   BLOB         NOT NULL,    -- 128-dim float32 array, pickled
    image_path      VARCHAR(300),
    angle           VARCHAR(30)  DEFAULT 'FRONT',   -- FRONT|LEFT|RIGHT|UP|DOWN
    quality_score   FLOAT        DEFAULT 1.0,
    source          VARCHAR(100),                   -- e.g. "police_database"
    added_by        VARCHAR(100),
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ─── Cameras Registry ────────────────────────────────────────
CREATE TABLE IF NOT EXISTS cameras (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    camera_id       VARCHAR(50)  UNIQUE NOT NULL,
    name            VARCHAR(150) NOT NULL,
    type            VARCHAR(30)  NOT NULL DEFAULT 'public',  -- public|private
    source          VARCHAR(300),                            -- URL or device index
    location        VARCHAR(300),
    latitude        DECIMAL(10,8),
    longitude       DECIMAL(11,8),
    installation_date DATE,
    last_maintenance  DATE,
    is_active       BOOLEAN      NOT NULL DEFAULT 1,
    status          VARCHAR(30)  DEFAULT 'ONLINE',  -- ONLINE|OFFLINE|MAINTENANCE
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ─── Detection Events ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS detections (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    detection_uuid  VARCHAR(50)  UNIQUE NOT NULL,
    camera_id       INTEGER      REFERENCES cameras(id),
    person_id       INTEGER      REFERENCES persons(id),  -- NULL if unknown
    is_known        BOOLEAN      NOT NULL DEFAULT 0,
    confidence      FLOAT        NOT NULL DEFAULT 0.0,    -- 0.0 – 1.0
    snapshot_path   VARCHAR(300),                         -- evidence image
    face_crop_path  VARCHAR(300),
    bounding_box    VARCHAR(100),                         -- "x,y,w,h"
    location_label  VARCHAR(200),
    detected_at     DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    processed       BOOLEAN      NOT NULL DEFAULT 0,
    notes           TEXT
);

-- ─── Alert Records ────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS alerts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_uuid      VARCHAR(50)  UNIQUE NOT NULL,
    detection_id    INTEGER      NOT NULL REFERENCES detections(id),
    person_id       INTEGER      REFERENCES persons(id),
    camera_id       INTEGER      REFERENCES cameras(id),
    alert_type      VARCHAR(50)  NOT NULL,   -- WANTED_DETECTED|UNKNOWN_PERSON|CROWD|INTRUSION
    priority        VARCHAR(20)  NOT NULL DEFAULT 'HIGH',
    status          VARCHAR(30)  NOT NULL DEFAULT 'PENDING',
                                 -- PENDING|SENT|ACKNOWLEDGED|RESOLVED|FALSE_ALARM
    message         TEXT,
    triggered_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    acknowledged_at DATETIME,
    resolved_at     DATETIME,
    acknowledged_by VARCHAR(100),
    notes           TEXT
);

-- ─── Notification Log ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS notifications (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_id        INTEGER      NOT NULL REFERENCES alerts(id),
    channel         VARCHAR(30)  NOT NULL,   -- SMS|EMAIL|WEBHOOK|PUSH
    recipient       VARCHAR(200) NOT NULL,
    status          VARCHAR(30)  NOT NULL DEFAULT 'PENDING',  -- PENDING|SENT|FAILED
    sent_at         DATETIME,
    error_message   TEXT,
    retry_count     INTEGER      DEFAULT 0,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ─── Officers / Users ─────────────────────────────────────────
CREATE TABLE IF NOT EXISTS officers (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    badge_number    VARCHAR(30)  UNIQUE NOT NULL,
    full_name       VARCHAR(150) NOT NULL,
    rank            VARCHAR(80),
    department      VARCHAR(150),
    phone           VARCHAR(30),
    email           VARCHAR(200) UNIQUE,
    role            VARCHAR(30)  NOT NULL DEFAULT 'OFFICER',
                                 -- ADMIN|SUPERVISOR|OFFICER|ANALYST|VIEWER
    password_hash   VARCHAR(256),
    is_active       BOOLEAN      NOT NULL DEFAULT 1,
    last_login      DATETIME,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ─── System Events Log ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS system_logs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type      VARCHAR(80)  NOT NULL,
    severity        VARCHAR(20)  NOT NULL DEFAULT 'INFO',
    component       VARCHAR(80),
    camera_id       INTEGER      REFERENCES cameras(id),
    officer_id      INTEGER      REFERENCES officers(id),
    message         TEXT,
    metadata        TEXT,   -- JSON blob for extra data
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ─── Indexes for Performance ─────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_detections_detected_at  ON detections(detected_at);
CREATE INDEX IF NOT EXISTS idx_detections_person_id    ON detections(person_id);
CREATE INDEX IF NOT EXISTS idx_detections_camera_id    ON detections(camera_id);
CREATE INDEX IF NOT EXISTS idx_alerts_status           ON alerts(status);
CREATE INDEX IF NOT EXISTS idx_alerts_triggered_at     ON alerts(triggered_at);
CREATE INDEX IF NOT EXISTS idx_alerts_priority         ON alerts(priority);
CREATE INDEX IF NOT EXISTS idx_face_encodings_person   ON face_encodings(person_id);
CREATE INDEX IF NOT EXISTS idx_persons_status          ON persons(status);
CREATE INDEX IF NOT EXISTS idx_persons_threat_level    ON persons(threat_level);

-- ─── Views for Quick Reporting ────────────────────────────────
CREATE VIEW IF NOT EXISTS v_active_alerts AS
    SELECT
        a.id, a.alert_uuid, a.alert_type, a.priority, a.status,
        a.triggered_at,
        p.full_name AS person_name, p.threat_level, p.crime_category,
        c.name AS camera_name, c.location AS camera_location, c.type AS camera_type,
        d.confidence, d.snapshot_path, d.bounding_box
    FROM alerts a
    LEFT JOIN persons  p ON a.person_id  = p.id
    LEFT JOIN cameras  c ON a.camera_id  = c.id
    LEFT JOIN detections d ON a.detection_id = d.id
    WHERE a.status IN ('PENDING', 'SENT')
    ORDER BY a.triggered_at DESC;

CREATE VIEW IF NOT EXISTS v_daily_stats AS
    SELECT
        DATE(detected_at)   AS detection_date,
        COUNT(*)            AS total_detections,
        SUM(is_known)       AS known_persons,
        COUNT(*) - SUM(is_known) AS unknown_persons,
        AVG(confidence)     AS avg_confidence
    FROM detections
    GROUP BY DATE(detected_at)
    ORDER BY detection_date DESC;

-- ─── Seed Data: Default Admin Officer ────────────────────────
INSERT OR IGNORE INTO officers (badge_number, full_name, rank, role, password_hash)
VALUES ('ADMIN001', 'System Administrator', 'Admin', 'ADMIN',
        'pbkdf2:sha256:260000$change_this_password_hash');

-- ─── Seed Data: Sample Cameras ───────────────────────────────
INSERT OR IGNORE INTO cameras (camera_id, name, type, source, location, is_active, status)
VALUES
    ('CAM_001', 'Main Entrance',    'public',  '0',                        'Building A - Main Door',    1, 'ONLINE'),
    ('CAM_002', 'Parking Lot',      'public',  'rtsp://192.168.1.101/s1',  'North Parking Lot',         0, 'OFFLINE'),
    ('CAM_003', 'Server Room',      'private', 'rtsp://192.168.1.102/s1',  'Data Center Level 2',       0, 'OFFLINE');
