import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.parent

TWITTER_API_KEY = os.getenv("TWITTER_API_KEY", "")
TWITTER_API_SECRET = os.getenv("TWITTER_API_SECRET", "")
TWITTER_ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN", "")
TWITTER_ACCESS_TOKEN_SECRET = os.getenv("TWITTER_ACCESS_TOKEN_SECRET", "")
TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN", "")

LINKEDIN_CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID", "")
LINKEDIN_CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET", "")
LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN", "")
LINKEDIN_PERSON_URN = os.getenv("LINKEDIN_PERSON_URN", "")

DASHBOARD_SECRET_KEY = os.getenv("DASHBOARD_SECRET_KEY", "dev-secret-key-change-in-production")
DASHBOARD_USERNAME = os.getenv("DASHBOARD_USERNAME", "admin")
DASHBOARD_PASSWORD = os.getenv("DASHBOARD_PASSWORD", "changeme")

DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "300"))
AUTO_POST_ENABLED = os.getenv("AUTO_POST_ENABLED", "false").lower() == "true"
POST_DELAY_SECONDS = int(os.getenv("POST_DELAY_SECONDS", "60"))

DB_PATH = BASE_DIR / "agent.db"

CATEGORY_HASHTAGS = {
    "00-general": ["#AppSec", "#Security", "#InfoSec"],
    "android": ["#Android", "#AppSec", "#MobileSecurity"],
    "c": ["#C", "#SystemsSecurity", "#AppSec"],
    "c++": ["#CPlusPlus", "#SystemsSecurity", "#AppSec"],
    "c-sharp": ["#CSharp", "#DotNet", "#AppSec"],
    "java": ["#Java", "#AppSec", "#JavaSecurity"],
    "node.js": ["#NodeJS", "#JavaScript", "#AppSec"],
    "php": ["#PHP", "#AppSec", "#WebSecurity"],
    "perl": ["#Perl", "#AppSec", "#Security"],
    "python": ["#Python", "#AppSec", "#PythonSecurity"],
    "ruby": ["#Ruby", "#RubyOnRails", "#AppSec"],
}

RESOURCE_TYPE_HASHTAGS = {
    "articles": ["#Article", "#Reading"],
    "books": ["#Book", "#Learning"],
    "books-and-ebooks": ["#Book", "#Learning"],
    "classes": ["#Course", "#Learning"],
    "websites": ["#Resource", "#WebSecurity"],
    "useful-libraries": ["#OpenSource", "#Library"],
    "tools": ["#Tool", "#Security"],
    "training": ["#Training", "#Learning"],
}
