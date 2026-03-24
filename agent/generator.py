import logging
import textwrap
from agent import database
from agent.config import CATEGORY_HASHTAGS, RESOURCE_TYPE_HASHTAGS

logger = logging.getLogger(__name__)

TWITTER_MAX_CHARS = 280
LINKEDIN_MAX_CHARS = 3000


def get_hashtags(category, resource_type):
    cat_key = category.lower()
    type_key = resource_type.lower().split("-")[0] if resource_type else ""

    hashtags = []
    for key, tags in CATEGORY_HASHTAGS.items():
        if key in cat_key or cat_key in key:
            hashtags.extend(tags)
            break

    for key, tags in RESOURCE_TYPE_HASHTAGS.items():
        if key in resource_type.lower():
            hashtags.extend(tags)
            break

    if not any(t == "#AppSec" for t in hashtags):
        hashtags.append("#AppSec")

    seen = set()
    unique = []
    for tag in hashtags:
        if tag not in seen:
            seen.add(tag)
            unique.append(tag)
    return unique[:5]


def build_twitter_post(name, url, remark, hashtags):
    tags_str = " ".join(hashtags)
    remark_clean = remark.strip() if remark else ""

    base = f"🔒 New #AwesomeAppSec resource: {name}\n{url}"
    with_remark = f"🔒 New #AwesomeAppSec resource: {name}\n{remark_clean}\n{url}" if remark_clean else base
    with_tags = f"{with_remark}\n{tags_str}"

    if len(with_tags) <= TWITTER_MAX_CHARS:
        return with_tags

    if len(with_remark) <= TWITTER_MAX_CHARS:
        return with_remark

    return base[:TWITTER_MAX_CHARS]


def build_twitter_thread(name, url, remark, hashtags, category):
    tags_str = " ".join(hashtags)
    category_label = category.replace("00-", "").replace("-", " ").title()
    remark_clean = remark.strip() if remark else ""

    tweet1 = f"🔒 New #AwesomeAppSec resource added!\n\n📌 {name}\n🏷️ Category: {category_label}\n\n{tags_str}"
    tweet2_parts = []
    if remark_clean:
        tweet2_parts.append(remark_clean)
    tweet2_parts.append(f"\n🔗 {url}")
    tweet2 = "\n".join(tweet2_parts)

    if len(tweet2) > TWITTER_MAX_CHARS:
        max_remark = TWITTER_MAX_CHARS - len(f"\n🔗 {url}") - 4
        truncated = remark_clean[:max_remark] + "…"
        tweet2 = f"{truncated}\n\n🔗 {url}"

    return [tweet1[:TWITTER_MAX_CHARS], tweet2[:TWITTER_MAX_CHARS]]


def build_linkedin_post(name, url, remark, hashtags, category, resource_type):
    category_label = category.replace("00-", "").replace("-", " ").title()
    type_label = resource_type.replace("-", " ").title()
    tags_str = " ".join(hashtags)
    remark_clean = remark.strip() if remark else ""

    lines = [
        f"🔒 New Application Security Resource Added to #AwesomeAppSec!",
        "",
        f"📌 {name}",
        f"🏷️ Category: {category_label} — {type_label}",
    ]

    if remark_clean:
        lines.append("")
        lines.append(remark_clean)

    lines += [
        "",
        f"🔗 {url}",
        "",
        tags_str,
    ]

    post = "\n".join(lines)
    if len(post) > LINKEDIN_MAX_CHARS:
        post = post[:LINKEDIN_MAX_CHARS - 3] + "..."
    return post


def generate_posts_for_resource(resource_id, name, url, remark, category, resource_type):
    hashtags = get_hashtags(category, resource_type)

    twitter_post = build_twitter_post(name, url, remark, hashtags)
    thread = build_twitter_thread(name, url, remark, hashtags, category)
    linkedin_post = build_linkedin_post(name, url, remark, hashtags, category, resource_type)

    twitter_id = database.insert_post(
        resource_id=resource_id,
        platform="twitter",
        content=twitter_post,
        thread_content=thread,
    )

    linkedin_id = database.insert_post(
        resource_id=resource_id,
        platform="linkedin",
        content=linkedin_post,
    )

    logger.info(
        "Generated posts for resource %s: twitter=%s linkedin=%s",
        resource_id,
        twitter_id,
        linkedin_id,
    )
    return twitter_id, linkedin_id


def regenerate_post(post_id):
    conn_data = database.get_connection()
    cursor = conn_data.cursor()
    cursor.execute("""
        SELECT p.*, r.name, r.url, r.remark, r.category, r.resource_type
        FROM posts p
        JOIN resources r ON p.resource_id = r.id
        WHERE p.id = ?
    """, (post_id,))
    row = cursor.fetchone()
    conn_data.close()

    if not row:
        return None

    row = dict(row)
    hashtags = get_hashtags(row["category"], row["resource_type"])

    if row["platform"] == "twitter":
        content = build_twitter_post(row["name"], row["url"], row["remark"], hashtags)
        thread = build_twitter_thread(row["name"], row["url"], row["remark"], hashtags, row["category"])
    else:
        content = build_linkedin_post(row["name"], row["url"], row["remark"], hashtags, row["category"], row["resource_type"])
        thread = None

    conn2 = database.get_connection()
    cursor2 = conn2.cursor()
    import json as _json
    cursor2.execute("""
        UPDATE posts SET content = ?, thread_content = ?, status = 'pending', error_message = NULL
        WHERE id = ?
    """, (content, _json.dumps(thread) if thread else None, post_id))
    conn2.commit()
    conn2.close()
    return content
