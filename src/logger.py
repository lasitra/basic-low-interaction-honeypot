import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path


class HoneypotLogger:
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self.text_log_path = self.log_dir / "honeypot.log"
        self.json_log_path = self.log_dir / "honeypot.json"

        # Console and text log configuration
        self.logger = logging.getLogger("honeypot")
        self.logger.setLevel(logging.INFO)
        self.logger.handlers.clear()

        formatter = logging.Formatter(
            "[%(asctime)s] [%(levelname)s] %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        self.logger.addHandler(stream_handler)

        self.file_handler = logging.FileHandler(self.text_log_path, encoding="utf-8")
        self.file_handler.setFormatter(formatter)
        self.logger.addHandler(self.file_handler)

    def close(self):
        for handler in list(self.logger.handlers):
            handler.close()
            self.logger.removeHandler(handler)

    def log_event(self, service: str, client_ip: str, client_port: int, event_type: str, data: dict | None = None):
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "service": service,
            "src_ip": client_ip,
            "src_port": client_port,
            "event": event_type,
            "data": data or {}
        }

        # Write structured JSON log
        with open(self.json_log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload) + "\n")

        # Human-readable log
        summary = f"[{service.upper()}] {client_ip}:{client_port} -> {event_type}"
        if data:
            summary += f" | {data}"
        self.logger.info(summary)
