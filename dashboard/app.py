import json
import logging
import os
from functools import wraps

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from agent import database
from agent.config import DASHBOARD_PASSWORD, DASHBOARD_SECRET_KEY, DASHBOARD_USERNAME
from agent.generator import generate_posts_for_resource, regenerate_post
from agent import twitter_client, linkedin_client

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app = Flask(__name__, template_folder="templates", static_folder="static")
app.secret_key = DASHBOARD_SECRET_KEY


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if username == DASHBOARD_USERNAME and password == DASHBOARD_PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("index"))
        flash("Invalid credentials", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    stats = database.get_stats()
    recent_resources = database.get_all_resources(limit=10)
    recent_posts = database.get_all_posts(limit=10)
    auto_post = database.get_setting("auto_post_enabled", "false") == "true"
    twitter_ok = twitter_client.is_configured()
    linkedin_ok = linkedin_client.is_configured()
    return render_template(
        "index.html",
        stats=stats,
        recent_resources=recent_resources,
        recent_posts=recent_posts,
        auto_post=auto_post,
        twitter_ok=twitter_ok,
        linkedin_ok=linkedin_ok,
    )


@app.route("/resources")
@login_required
def resources():
    page = int(request.args.get("page", 1))
    per_page = 20
    offset = (page - 1) * per_page
    items = database.get_all_resources(limit=per_page, offset=offset)
    return render_template("resources.html", resources=items, page=page)


@app.route("/resources/<int:resource_id>/generate", methods=["POST"])
@login_required
def generate_resource_posts(resource_id):
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM resources WHERE id = ?", (resource_id,))
    resource = cursor.fetchone()
    conn.close()

    if not resource:
        flash("Resource not found", "danger")
        return redirect(url_for("resources"))

    resource = dict(resource)
    generate_posts_for_resource(
        resource_id,
        resource["name"],
        resource["url"],
        resource["remark"],
        resource["category"],
        resource["resource_type"],
    )
    database.mark_resource_processed(resource_id)
    flash(f"Posts generated for: {resource['name']}", "success")
    return redirect(url_for("posts"))


@app.route("/posts")
@login_required
def posts():
    page = int(request.args.get("page", 1))
    per_page = 20
    offset = (page - 1) * per_page
    items = database.get_all_posts(limit=per_page, offset=offset)
    for item in items:
        if item.get("thread_content"):
            try:
                item["thread_content"] = json.loads(item["thread_content"])
            except (json.JSONDecodeError, TypeError):
                pass
    return render_template("history.html", posts=items, page=page)


@app.route("/posts/<int:post_id>/publish", methods=["POST"])
@login_required
def publish_post(post_id):
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM posts WHERE id = ?", (post_id,))
    post = cursor.fetchone()
    conn.close()

    if not post:
        flash("Post not found", "danger")
        return redirect(url_for("posts"))

    post = dict(post)
    platform = post["platform"]

    if platform == "twitter":
        if not twitter_client.is_configured():
            flash("Twitter API credentials not configured", "danger")
            return redirect(url_for("posts"))
        success = twitter_client.post_tweet(post_id)
    elif platform == "linkedin":
        if not linkedin_client.is_configured():
            flash("LinkedIn API credentials not configured", "danger")
            return redirect(url_for("posts"))
        success = linkedin_client.post_to_linkedin(post_id)
    else:
        flash(f"Unknown platform: {platform}", "danger")
        return redirect(url_for("posts"))

    if success:
        flash(f"Post published to {platform.title()}!", "success")
    else:
        flash(f"Failed to publish post to {platform.title()}. Check logs.", "danger")

    return redirect(url_for("posts"))


@app.route("/posts/<int:post_id>/regenerate", methods=["POST"])
@login_required
def regenerate_post_route(post_id):
    content = regenerate_post(post_id)
    if content:
        flash("Post content regenerated", "success")
    else:
        flash("Failed to regenerate post", "danger")
    return redirect(url_for("posts"))


@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        auto_post = "true" if request.form.get("auto_post") else "false"
        database.set_setting("auto_post_enabled", auto_post)
        flash("Settings saved", "success")
        return redirect(url_for("settings"))

    auto_post = database.get_setting("auto_post_enabled", "false") == "true"
    twitter_ok = twitter_client.is_configured()
    linkedin_ok = linkedin_client.is_configured()
    from agent.config import (
        TWITTER_API_KEY, LINKEDIN_CLIENT_ID,
        DATA_DIR, POLL_INTERVAL_SECONDS,
    )
    return render_template(
        "settings.html",
        auto_post=auto_post,
        twitter_ok=twitter_ok,
        linkedin_ok=linkedin_ok,
        twitter_key_set=bool(TWITTER_API_KEY),
        linkedin_id_set=bool(LINKEDIN_CLIENT_ID),
        data_dir=str(DATA_DIR),
        poll_interval=POLL_INTERVAL_SECONDS,
    )


@app.route("/api/stats")
@login_required
def api_stats():
    return jsonify(database.get_stats())


@app.route("/api/scan", methods=["POST"])
@login_required
def api_scan():
    from agent.monitor import scan_data_directory
    scan_data_directory()
    return jsonify({"status": "ok", "message": "Scan triggered"})


def create_app():
    database.init_db()
    return app


if __name__ == "__main__":
    database.init_db()
    from agent.monitor import MonitorThread
    from agent.scheduler import start_scheduler

    monitor = MonitorThread()
    monitor.start()
    start_scheduler()

    app.run(host="0.0.0.0", port=5000, debug=False)
