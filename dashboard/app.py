import os
from flask import Flask, render_template, request, redirect, url_for, flash
from agent.config import Config
from agent.database import db, Resource, SocialPost
from agent.monitor import start_monitoring, scan_existing
from agent.scheduler import start_scheduler, process_pending_resources
import threading

def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = Config.DATABASE_URL
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = Config.SECRET_KEY

    db.init_app(app)

    with app.app_context():
        db.create_all()
        # Initial scan of data directory
        scan_existing(app)

    @app.route('/')
    def index():
        resources = Resource.query.order_by(Resource.date_added.desc()).limit(10).all()
        stats = {
            'total_resources': Resource.query.count(),
            'pending_posts': SocialPost.query.filter_by(status='pending').count(),
            'posted_count': SocialPost.query.filter_by(status='posted').count(),
            'failed_count': SocialPost.query.filter_by(status='failed').count(),
        }
        return render_template('index.html', resources=resources, stats=stats)

    @app.route('/history')
    def history():
        posts = SocialPost.query.order_by(SocialPost.created_at.desc()).all()
        return render_template('history.html', posts=posts)

    @app.route('/settings')
    def settings():
        return render_template('settings.html', config=Config)

    @app.route('/trigger-scan', methods=['POST'])
    def trigger_scan():
        scan_existing(app)
        flash('Data directory scanned for new resources.')
        return redirect(url_for('index'))

    @app.route('/trigger-post', methods=['POST'])
    def trigger_post():
        process_pending_resources(app)
        flash('Social media posting process triggered.')
        return redirect(url_for('index'))

    return app

if __name__ == '__main__':
    app = create_app()
    
    # Start background services
    monitor = start_monitoring(app)
    scheduler = start_scheduler(app)
    
    try:
        app.run(host='0.0.0.0', port=5000)
    finally:
        monitor.stop()
        scheduler.shutdown()
