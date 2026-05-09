"""
FaceGuard AI — Main Processing Engine
Orchestrates cameras, face recognition, alerting, and the web server.

Usage:
    python main.py                    # Start full system
    python main.py --web-only         # Dashboard only (no camera processing)
    python main.py --enroll <image>   # Enroll a person from image
"""

import os
import sys
import cv2
import time
import uuid
import logging
import argparse
import threading
import signal
from datetime import datetime
from pathlib import Path

# ─── Setup sys path so submodules resolve correctly ──────────────────────────
sys.path.insert(0, str(Path(__file__).parent))

import config as cfg
from database.db_manager import DatabaseManager
from recognition.face_recognizer import FaceRecognizer
from recognition.camera_manager import CameraManager
from alerts.alert_system import AlertSystem
from utils.logger import setup_logging

# Initialize logging
setup_logging(cfg.LOGGING)
logger = logging.getLogger("faceguard.main")


class FaceGuardEngine:
    """
    Core engine that ties together:
      - DatabaseManager    — SQLite/MySQL/PostgreSQL persistence
      - CameraManager      — Multi-source video feed management
      - FaceRecognizer     — AI face encoding + identification
      - AlertSystem        — Multi-channel police notification
    """

    def __init__(self):
        logger.info("=" * 60)
        logger.info("  FaceGuard AI — Initializing")
        logger.info("=" * 60)

        # Ensure required directories exist
        for d in [cfg.LOGS_DIR, cfg.FACES_DIR,
                  cfg.MODELS_DIR, cfg.KNOWN_FACES_DIR]:
            d.mkdir(parents=True, exist_ok=True)

        # Core components
        self.db          = DatabaseManager(cfg.DATABASE)
        self.recognizer  = FaceRecognizer(cfg.RECOGNITION, self.db)
        self.cameras     = CameraManager(cfg.CAMERAS, self.db)
        self.alert_sys   = AlertSystem(cfg, self.db)

        self._running    = False
        self._frame_skip_counter: dict = {}

        # Load watchlist into memory
        self.recognizer.load_known_faces()
        logger.info(f"Watchlist loaded: {self.recognizer.known_count} face(s)")

    # ─── Start / Stop ────────────────────────────────────────────────────────

    def start(self, with_web: bool = True, with_display: bool = False):
        """Start all subsystems."""
        self._running = True

        # Start cameras
        self.cameras.start_all()
        logger.info(f"Active cameras: {self.cameras.active_cameras}")

        # Start web dashboard in background
        if with_web:
            web_thread = threading.Thread(
                target=self._run_web_server, daemon=True, name="web-server"
            )
            web_thread.start()

        # Main processing loop
        logger.info("Starting face recognition processing loop...")
        self._processing_loop(with_display=with_display)

    def stop(self):
        logger.info("Shutting down FaceGuard AI...")
        self._running = False
        self.cameras.stop_all()

    # ─── Core Processing Loop ────────────────────────────────────────────────

    def _processing_loop(self, with_display: bool = False):
        """Read frames from all cameras and run face recognition on each."""
        process_every = cfg.RECOGNITION.get("process_every_n_frames", 2)

        while self._running:
            frames = self.cameras.get_all_frames()

            for camera_id, frame in frames.items():
                if frame is None:
                    continue

                # Frame-skip for performance
                skip_n = self._frame_skip_counter.get(camera_id, 0)
                self._frame_skip_counter[camera_id] = (skip_n + 1) % process_every
                if skip_n != 0:
                    continue

                # Run recognition
                results = self.recognizer.identify_faces(frame)

                for result in results:
                    # Save snapshot evidence if alert-worthy
                    snapshot_path = None
                    if result["is_known"] or cfg.ALERTS.get("save_evidence", True):
                        snapshot_path = self._save_snapshot(frame, camera_id, result)

                    # Process alert
                    self.alert_sys.process_detection(result, camera_id, snapshot_path)

                # Optional live display window
                if with_display:
                    annotated = self.recognizer.draw_results(frame.copy(), results)
                    cv2.imshow(f"FaceGuard — {camera_id}", annotated)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        self.stop()
                        break

            time.sleep(0.01)  # Yield CPU

        if with_display:
            cv2.destroyAllWindows()

    # ─── Helpers ─────────────────────────────────────────────────────────────

    def _save_snapshot(self, frame, camera_id: str, result: dict) -> str:
        """Save the annotated frame as evidence JPEG."""
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        uid = str(uuid.uuid4())[:8]
        name = f"{camera_id}_{ts}_{uid}.jpg"
        path = cfg.FACES_DIR / name

        # Crop the face region
        try:
            top, right, bottom, left = result["location"]
            padding = 20
            h, w = frame.shape[:2]
            face_crop = frame[
                max(0, top - padding): min(h, bottom + padding),
                max(0, left - padding): min(w, right + padding),
            ]
            cv2.imwrite(str(path), face_crop)
        except Exception:
            cv2.imwrite(str(path), frame)

        return str(path)

    def _run_web_server(self):
        """Launch Flask web dashboard."""
        try:
            from web.app import create_app
            app = create_app(self)
            app.run(
                host=cfg.WEB["host"],
                port=cfg.WEB["port"],
                debug=False,
                use_reloader=False,
            )
        except Exception as e:
            logger.error(f"Web server failed: {e}")

    # ─── CLI Tools ───────────────────────────────────────────────────────────

    def enroll_person(self, image_paths: list, person_data: dict) -> int:
        """Add a new person to the watchlist and enroll their face(s)."""
        person_db_id = self.db.add_person(person_data)
        logger.info(f"Person added: id={person_db_id} name={person_data['full_name']}")

        for path in image_paths:
            ok = self.recognizer.add_face_from_image(
                path, person_db_id,
                source="manual_enrollment"
            )
            logger.info(f"  Enrolled face from {path}: {'OK' if ok else 'FAILED'}")

        return person_db_id

    def reload_watchlist(self):
        """Hot-reload face encodings from DB without restarting."""
        self.recognizer.load_known_faces()
        logger.info(f"Watchlist reloaded: {self.recognizer.known_count} face(s)")


# ─── Signal Handler ──────────────────────────────────────────────────────────

engine: FaceGuardEngine = None

def _handle_signal(sig, frame):
    logger.info(f"Signal {sig} received. Shutting down...")
    if engine:
        engine.stop()
    sys.exit(0)


# ─── CLI Entry Point ─────────────────────────────────────────────────────────

def main():
    global engine

    parser = argparse.ArgumentParser(
        description="FaceGuard AI — Face Recognition Alert System"
    )
    parser.add_argument("--web-only",    action="store_true",
                        help="Start dashboard only (no camera processing)")
    parser.add_argument("--display",     action="store_true",
                        help="Show live annotated camera windows")
    parser.add_argument("--enroll",      nargs="+", metavar="IMAGE",
                        help="Enroll person from image file(s)")
    parser.add_argument("--name",        default="Unknown Person")
    parser.add_argument("--threat",      default="HIGH",
                        choices=["CRITICAL", "HIGH", "MEDIUM", "LOW"])
    parser.add_argument("--status",      default="WANTED",
                        choices=["WANTED", "MISSING", "PERSON_OF_INTEREST"])
    parser.add_argument("--crime",       default="")
    parser.add_argument("--case",        default="")
    args = parser.parse_args()

    signal.signal(signal.SIGINT,  _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    engine = FaceGuardEngine()

    if args.enroll:
        person_data = {
            "full_name":      args.name,
            "threat_level":   args.threat,
            "status":         args.status,
            "crime_category": args.crime,
            "case_number":    args.case,
        }
        engine.enroll_person(args.enroll, person_data)
        logger.info("Enrollment complete. Exiting.")
        return

    if args.web_only:
        logger.info("Starting in web-only mode (no camera processing)")
        engine._run_web_server()
    else:
        engine.start(with_web=True, with_display=args.display)


if __name__ == "__main__":
    main()
