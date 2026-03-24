#!/usr/bin/env python3
"""
Entry point for the Awesome AppSec Agent.

Starts the file monitor, background scheduler, and Flask dashboard.

Usage:
    python run.py [--host HOST] [--port PORT] [--no-monitor]
"""
import argparse
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Awesome AppSec Social Media Agent")
    parser.add_argument("--host", default="0.0.0.0", help="Dashboard host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=5000, help="Dashboard port (default: 5000)")
    parser.add_argument("--no-monitor", action="store_true", help="Skip file system monitor")
    parser.add_argument("--debug", action="store_true", help="Enable Flask debug mode")
    args = parser.parse_args()

    from agent import database
    database.init_db()
    logger.info("Database initialised at %s", database.DB_PATH)

    if not args.no_monitor:
        from agent.monitor import MonitorThread
        monitor = MonitorThread()
        monitor.start()
        logger.info("Monitor thread started")

    from agent.scheduler import start_scheduler
    start_scheduler()
    logger.info("Scheduler started")

    from dashboard.app import app
    logger.info("Starting dashboard on http://%s:%d", args.host, args.port)
    app.run(host=args.host, port=args.port, debug=args.debug, use_reloader=False)


if __name__ == "__main__":
    main()
