from pymongo import MongoClient
from .config import MONGODB_URI, MONGODB_DATABASE

client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
db = client[MONGODB_DATABASE]

# Collections
users = db["users"]
workspaces = db["workspaces"]
bookings = db["bookings"]
proposals = db["proposals"]
price_monitor = db["price_monitor"]
bio_links = db["bio_links"]
testimonials = db["testimonials"]
sheet_cleaner = db["sheet_cleaner"]
status_page = db["status_page"]
contracts = db["contracts"]

# Create indexes
users.create_index("email", unique=True)
workspaces.create_index("slug", unique=True)
workspaces.create_index("owner_email", unique=True)