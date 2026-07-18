from pymongo import MongoClient
from app.config import get_settings
import certifi

settings = get_settings()

# MongoDB client
client = MongoClient(settings.MONGODB_URL, tlsCAFile=certifi.where())
db = client[settings.DATABASE_NAME]

# Collections
admins_collection = db["admins"]
users_collection = db["users"]
car_parts_catalog_collection = db["car_parts_catalog"]

# Create indexes
def init_db():
    """Initialize database indexes"""
    # Admins indexes
    admins_collection.create_index("email", unique=True)
    
    # Users indexes
    users_collection.create_index("email", unique=True)
    
    # Car parts catalog indexes
    car_parts_catalog_collection.create_index("year", unique=True)
    car_parts_catalog_collection.create_index([("year", 1), ("make", 1)])
    car_parts_catalog_collection.create_index([("year", 1), ("make", 1), ("model", 1)])
    
    print("Database indexes created successfully")
