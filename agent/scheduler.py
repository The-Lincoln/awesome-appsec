import logging
from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from agent import database
from agent.config import AUTO_POST_ENABLED, POST_DELAY_SECONDS
from agent import twitter_client, linkedin_client

logger = logging.getLogger(__name__)

_scheduler = None


def process_pending_posts():
    if not database.get_setting("auto_post_enabled", "false") == "true":
        logger.debug("Auto-posting is disabled, skipping")
        return

    pending = database.get_pending_posts()
    if not pending:
        return

    logger.info("Processing %d pending posts", len(pending))
    for post in pending:
        platform = post["platform"]
        post_id = post["id"]

        try:
            if platform == "twitter":
                if twitter_client.is_configured():
                    success = twitter_client.post_tweet(post_id)
                    if success:
                        logger.info("Auto-posted tweet for post %s", post_id)
                else:
                    logger.warning("Twitter not configured, skipping post %s", post_id)
            elif platform == "linkedin":
                if linkedin_client.is_configured():
                    success = linkedin_client.post_to_linkedin(post_id)
                    if success:
                        logger.info("Auto-posted LinkedIn for post %s", post_id)
                else:
                    logger.warning("LinkedIn not configured, skipping post %s", post_id)
        except Exception as e:
            logger.error("Error processing post %s: %s", post_id, e)
            database.update_post_status(post_id, "failed", error_message=str(e))


def start_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        return _scheduler

    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(
        process_pending_posts,
        trigger=IntervalTrigger(seconds=max(POST_DELAY_SECONDS, 60)),
        id="process_pending_posts",
        name="Process Pending Social Posts",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Scheduler started")

    if AUTO_POST_ENABLED:
        database.set_setting("auto_post_enabled", "true")
    return _scheduler


def stop_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")


def get_scheduler():
    return _scheduler
