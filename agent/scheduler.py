from apscheduler.schedulers.background import BackgroundScheduler
from agent.database import db, Resource, SocialPost
from agent.generator import PostGenerator
from agent.twitter_client import TwitterClient
from agent.linkedin_client import LinkedInClient
from datetime import datetime

def process_pending_resources(app):
    with app.app_context():
        # Find resources that haven't been processed
        resources = Resource.query.filter_by(processed=False).all()
        
        generator = PostGenerator()
        twitter = TwitterClient()
        linkedin = LinkedInClient()

        for resource in resources:
            print(f"Processing resource: {resource.name}")
            
            # Twitter
            tw_content = generator.generate_twitter_post(resource)
            tw_post = SocialPost(resource_id=resource.id, platform='twitter', content=tw_content)
            db.session.add(tw_post)
            db.session.flush()
            
            tw_id, tw_error = twitter.post(tw_content)
            if tw_id:
                tw_post.status = 'posted'
                tw_post.external_id = str(tw_id)
                tw_post.posted_at = datetime.utcnow()
            else:
                tw_post.status = 'failed'
                tw_post.error_message = tw_error

            # LinkedIn
            li_content = generator.generate_linkedin_post(resource)
            li_post = SocialPost(resource_id=resource.id, platform='linkedin', content=li_content)
            db.session.add(li_post)
            db.session.flush()
            
            li_id, li_error = linkedin.post(li_content)
            if li_id:
                li_post.status = 'posted'
                li_post.external_id = str(li_id)
                li_post.posted_at = datetime.utcnow()
            else:
                li_post.status = 'failed'
                li_post.error_message = li_error

            resource.processed = True
            db.session.commit()

def start_scheduler(app):
    scheduler = BackgroundScheduler()
    # Check for new resources every 5 minutes
    scheduler.add_job(func=process_pending_resources, trigger="interval", minutes=5, args=[app])
    scheduler.start()
    return scheduler
