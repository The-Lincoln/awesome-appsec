import json
import logging

import tweepy

from agent.config import (
    TWITTER_ACCESS_TOKEN,
    TWITTER_ACCESS_TOKEN_SECRET,
    TWITTER_API_KEY,
    TWITTER_API_SECRET,
    TWITTER_BEARER_TOKEN,
)
from agent import database

logger = logging.getLogger(__name__)


def _get_client():
    if not all([TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET]):
        raise ValueError("Twitter API credentials are not configured")
    return tweepy.Client(
        bearer_token=TWITTER_BEARER_TOKEN,
        consumer_key=TWITTER_API_KEY,
        consumer_secret=TWITTER_API_SECRET,
        access_token=TWITTER_ACCESS_TOKEN,
        access_token_secret=TWITTER_ACCESS_TOKEN_SECRET,
        wait_on_rate_limit=True,
    )


def post_tweet(post_id):
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM posts WHERE id = ?", (post_id,))
    post = cursor.fetchone()
    conn.close()

    if not post:
        logger.error("Post %s not found", post_id)
        return False

    post = dict(post)
    thread_data = json.loads(post["thread_content"]) if post.get("thread_content") else None

    try:
        client = _get_client()

        if thread_data and len(thread_data) > 1:
            response = client.create_tweet(text=thread_data[0])
            first_id = response.data["id"]
            reply_to = first_id
            for tweet_text in thread_data[1:]:
                r = client.create_tweet(
                    text=tweet_text,
                    in_reply_to_tweet_id=reply_to,
                )
                reply_to = r.data["id"]
            platform_id = str(first_id)
        else:
            response = client.create_tweet(text=post["content"])
            platform_id = str(response.data["id"])

        database.update_post_status(post_id, "posted", platform_post_id=platform_id)
        logger.info("Tweet posted successfully for post %s (tweet_id=%s)", post_id, platform_id)
        return True

    except tweepy.TweepyException as e:
        error_msg = str(e)
        logger.error("Failed to post tweet for post %s: %s", post_id, error_msg)
        database.update_post_status(post_id, "failed", error_message=error_msg)
        return False
    except ValueError as e:
        error_msg = str(e)
        logger.error("Twitter config error: %s", error_msg)
        database.update_post_status(post_id, "failed", error_message=error_msg)
        return False


def is_configured():
    return all([TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET])
