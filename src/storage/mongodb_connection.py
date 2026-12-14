from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

# ==========================================
# MongoDB Configuration
# ==========================================

MONGO_URI = "mongodb://127.0.0.1:27017/"

DATABASE_NAME = "football_performance_db"


# ==========================================
# MongoDB Collections
# ==========================================

COLLECTIONS = [
    "gps_telemetry",
    "players",
    "sessions",
    "match_statistics",
    "player_performance"
]


# ==========================================
# Database Connection
# ==========================================

def get_database():
    """
    Connect to MongoDB and return the project database.
    """

    try:
        client = MongoClient(
            MONGO_URI,
            serverSelectionTimeoutMS=5000
        )

        # Verify connection
        client.admin.command("ping")

        print("MongoDB connection successful!")

        db = client[DATABASE_NAME]

        return client, db

    except (ConnectionFailure, ServerSelectionTimeoutError) as error:
        print(f"MongoDB connection failed: {error}")
        raise


# ==========================================
# Collection Validation
# ==========================================

def check_collections(db):
    """
    Check that all required collections exist.
    """

    existing = db.list_collection_names()

    print("\nMongoDB Collections:")

    for collection in COLLECTIONS:

        status = (
            "EXISTS"
            if collection in existing
            else "MISSING"
        )

        print(f"{collection}: {status}")


# ==========================================
# Main Execution
# ==========================================

if __name__ == "__main__":

    client, db = get_database()

    check_collections(db)

    client.close()

    print("\nMongoDB connection closed.")