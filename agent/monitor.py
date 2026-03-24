import json
import logging
import os
from pathlib import Path
from threading import Thread
from time import sleep

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from agent import database
from agent.config import DATA_DIR, POLL_INTERVAL_SECONDS
from agent.generator import generate_posts_for_resource

logger = logging.getLogger(__name__)


def parse_resource_path(file_path):
    path = Path(file_path)
    data_dir = Path(DATA_DIR)
    try:
        rel = path.relative_to(data_dir)
    except ValueError:
        return None, None

    parts = rel.parts
    if len(parts) < 2:
        return None, None

    category = parts[0].lower()
    resource_type_parts = parts[1:-1] if len(parts) > 2 else parts[1:2]
    resource_type = "-".join(p.lower() for p in resource_type_parts)
    return category, resource_type


def load_json_resource(file_path):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data
    except (json.JSONDecodeError, OSError) as e:
        logger.warning("Failed to load %s: %s", file_path, e)
        return None


def process_new_file(file_path):
    file_path = str(file_path)
    if not file_path.endswith(".json"):
        return

    if database.get_resource_by_path(file_path):
        return

    data = load_json_resource(file_path)
    if not data:
        return

    name = data.get("name", "").strip()
    url = data.get("url", "").strip()
    if not name or not url:
        logger.warning("Skipping %s: missing name or url", file_path)
        return

    category, resource_type = parse_resource_path(file_path)
    if not category:
        logger.warning("Could not determine category for %s", file_path)
        return

    resource_id = database.insert_resource(
        file_path=file_path,
        name=name,
        url=url,
        remark=data.get("remark", ""),
        resource_date=data.get("date", ""),
        free=data.get("free", True),
        category=category,
        resource_type=resource_type,
    )

    if resource_id:
        logger.info("Detected new resource: %s (id=%s)", name, resource_id)
        generate_posts_for_resource(resource_id, name, url, data.get("remark", ""), category, resource_type)


def scan_data_directory():
    data_dir = Path(DATA_DIR)
    if not data_dir.exists():
        logger.error("Data directory does not exist: %s", data_dir)
        return

    for json_file in data_dir.rglob("*.json"):
        process_new_file(json_file)


class JsonResourceHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory and event.src_path.endswith(".json"):
            logger.info("File system event: new file %s", event.src_path)
            sleep(0.5)
            process_new_file(event.src_path)

    def on_moved(self, event):
        if not event.is_directory and event.dest_path.endswith(".json"):
            logger.info("File system event: moved to %s", event.dest_path)
            sleep(0.5)
            process_new_file(event.dest_path)


class MonitorThread(Thread):
    def __init__(self):
        super().__init__(daemon=True, name="monitor-thread")
        self._observer = None
        self._running = False

    def run(self):
        self._running = True
        data_dir = str(DATA_DIR)

        self._observer = Observer()
        handler = JsonResourceHandler()
        self._observer.schedule(handler, data_dir, recursive=True)
        self._observer.start()
        logger.info("File system watcher started on %s", data_dir)

        scan_data_directory()

        try:
            while self._running:
                sleep(POLL_INTERVAL_SECONDS)
                logger.debug("Periodic scan of data directory")
                scan_data_directory()
        finally:
            self._observer.stop()
            self._observer.join()
            logger.info("Monitor thread stopped")

    def stop(self):
        self._running = False
        if self._observer:
            self._observer.stop()
