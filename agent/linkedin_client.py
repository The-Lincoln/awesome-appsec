import logging
import requests

from agent.config import LINKEDIN_ACCESS_TOKEN, LINKEDIN_PERSON_URN
from agent import database

logger = logging.getLogger(__name__)

LINKEDIN_API_BASE = "https://api.linkedin.com/v2"


def _get_headers():
    if not LINKEDIN_ACCESS_TOKEN:
        raise ValueError("LinkedIn access token is not configured")
    return {
        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }


def post_to_linkedin(post_id):
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM posts WHERE id = ?", (post_id,))
    post = cursor.fetchone()
    conn.close()

    if not post:
        logger.error("Post %s not found", post_id)
        return False

    post = dict(post)

    try:
        headers = _get_headers()
        person_urn = LINKEDIN_PERSON_URN
        if not person_urn:
            raise ValueError("LinkedIn person URN is not configured")

        payload = {
            "author": person_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {
                        "text": post["content"]
                    },
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            },
        }

        response = requests.post(
            f"{LINKEDIN_API_BASE}/ugcPosts",
            json=payload,
            headers=headers,
            timeout=30,
        )
        response.raise_for_status()

        post_urn = response.headers.get("x-restli-id", "")
        database.update_post_status(post_id, "posted", platform_post_id=post_urn)
        logger.info("LinkedIn post published for post %s (urn=%s)", post_id, post_urn)
        return True

    except requests.HTTPError as e:
        error_msg = f"HTTP {e.response.status_code}: {e.response.text}"
        logger.error("Failed to post to LinkedIn for post %s: %s", post_id, error_msg)
        database.update_post_status(post_id, "failed", error_message=error_msg)
        return False
    except ValueError as e:
        error_msg = str(e)
        logger.error("LinkedIn config error: %s", error_msg)
        database.update_post_status(post_id, "failed", error_message=error_msg)
        return False


def is_configured():
    return bool(LINKEDIN_ACCESS_TOKEN and LINKEDIN_PERSON_URN)
