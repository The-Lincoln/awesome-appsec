from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Resource(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    file_path = db.Column(db.String(500), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    category = db.Column(db.String(100))
    resource_type = db.Column(db.String(100))
    date_added = db.Column(db.DateTime, default=datetime.utcnow)
    processed = db.Column(db.Boolean, default=False)

class SocialPost(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    resource_id = db.Column(db.Integer, db.ForeignKey('resource.id'), nullable=False)
    platform = db.Column(db.String(50), nullable=False) # 'twitter', 'linkedin'
    content = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(50), default='pending') # 'pending', 'posted', 'failed'
    external_id = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    posted_at = db.Column(db.DateTime)
    error_message = db.Column(db.Text)

    resource = db.relationship('Resource', backref=db.backref('posts', lazy=True))
