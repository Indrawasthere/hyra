import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

async def update_email():
    client = AsyncIOMotorClient("mongodb://localhost:27017")
    db = client["hris_ai_database"]
    
    result = await db.users.update_one(
        {"email": "admin@rayfala.ai"},
        {"$set": {"email": "admin@dacode.ai"}}
    )
    
    print(f"✅ Updated {result.modified_count} user(s)")
    
    # Verify
    user = await db.users.find_one({"email": "admin@dacode.ai"})
    if user:
        print(f"✅ New email: {user['email']}")
    
    client.close()

asyncio.run(update_email())