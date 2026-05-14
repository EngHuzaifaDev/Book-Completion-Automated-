from pymongo import MongoClient
from app.core.config import settings

client = MongoClient(settings.MONGO_URI)
db = client[settings.DB_NAME]

# Collections
users_collection = db["users"]
sessions_collection = db["sessions"]

# Indexes for better performance
users_collection.create_index("email", unique=True)
users_collection.create_index("username", unique=True)
sessions_collection.create_index("session_id", unique=True)
sessions_collection.create_index("expires_at", expireAfterSeconds=0)  # TTL index