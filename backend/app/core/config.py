import os
from dotenv import load_dotenv

load_dotenv()

MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DATABASE: str = os.getenv("MONGODB_DATABASE", "micro_saas")
SECRET_KEY: str = os.getenv("SECRET_KEY", "micro-saas-secret-key-change-in-production")
ALGORITHM: str = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES: int = 30 * 24 * 60  # 30 days
REFRESH_TOKEN_EXPIRE_DAYS: int = 30
FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")

# Plan limits
PLAN_LIMITS = {
    "free": {
        "max_bookings": 3,
        "max_proposals": 3,
        "max_urls_monitor": 3,
        "max_testimonials": 5,
        "max_contracts": 1,
    },
    "pro": {
        "max_bookings": -1,  # Unlimited
        "max_proposals": -1,
        "max_urls_monitor": -1,
        "max_testimonials": -1,
        "max_contracts": -1,
    }
}