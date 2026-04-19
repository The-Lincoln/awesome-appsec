import tweepy
from agent.config import Config

class TwitterClient:
    def __init__(self):
        self.client = None
        if all([Config.TWITTER_CONSUMER_KEY, Config.TWITTER_CONSUMER_SECRET,
                Config.TWITTER_ACCESS_TOKEN, Config.TWITTER_ACCESS_TOKEN_SECRET]):
            self.client = tweepy.Client(
                consumer_key=Config.TWITTER_CONSUMER_KEY,
                consumer_secret=Config.TWITTER_CONSUMER_SECRET,
                access_token=Config.TWITTER_ACCESS_TOKEN,
                access_token_secret=Config.TWITTER_ACCESS_TOKEN_SECRET
            )

    def post(self, text):
        if not self.client:
            print("Twitter client not configured")
            return None, "Not configured"
        
        try:
            response = self.client.create_tweet(text=text)
            return response.data['id'], None
        except Exception as e:
            return None, str(e)
