import json
import os
import certifi
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime
from pathlib import Path

# Configuration
MONGO_URI = os.getenv('MONGO_URI', "mongodb://localhost:27017/")
DATABASE_NAME = "car_dealership"
COLLECTION_NAME = "calls"
JSON_FILE_PATH = Path(__file__).parent.parent.parent / "car_dealership.calls.json"

def import_calls():
    # Connect to MongoDB
    client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
    db = client[DATABASE_NAME]
    collection = db[COLLECTION_NAME]

    print(f"Connecting to MongoDB at {MONGO_URI}...")
    print(f"Targeting database: {DATABASE_NAME}, collection: {COLLECTION_NAME}")

    if not JSON_FILE_PATH.exists():
        print(f"❌ Error: JSON file not found at {JSON_FILE_PATH}")
        return

    print(f"Loading data from {JSON_FILE_PATH}...")
    try:
        with open(JSON_FILE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Error reading JSON: {e}")
        return

    if not isinstance(data, list):
        print("❌ Error: JSON data is not a list of calls.")
        return

    print(f"Found {len(data)} calls to import.")

    inserted_count = 0
    skipped_count = 0

    for call in data:
        # Handle BSON-specific JSON formats (like $oid)
        # Convert _id if it's in {$oid: ...} format
        if "_id" in call and isinstance(call["_id"], dict) and "$oid" in call["_id"]:
            call["_id"] = ObjectId(call["_id"]["$oid"])
        
        # Convert lead_id if it's in {$oid: ...} format
        if "lead_id" in call and isinstance(call["lead_id"], dict) and "$oid" in call["lead_id"]:
            call["lead_id"] = ObjectId(call["lead_id"]["$oid"])

        # Check if call already exists (by conversation_id or _id)
        existing = None
        if "conversation_id" in call:
            existing = collection.find_one({"conversation_id": call["conversation_id"]})
        elif "_id" in call:
            existing = collection.find_one({"_id": call["_id"]})

        if existing:
            print(f"Skipping existing call: {call.get('conversation_id', call.get('_id'))}")
            skipped_count += 1
            continue

        try:
            collection.insert_one(call)
            inserted_count += 1
            print(f"✅ Imported call: {call.get('conversation_id', call.get('_id'))}")
        except Exception as e:
            print(f"❌ Error inserting call {call.get('conversation_id')}: {e}")

    print("\n" + "="*30)
    print("Import Summary:")
    print(f"Total processed: {len(data)}")
    print(f"Newly inserted: {inserted_count}")
    print(f"Skipped (existing): {skipped_count}")
    print("="*30)

if __name__ == "__main__":
    import_calls()
