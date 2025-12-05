"""
Deep debug authentication with detailed logging
"""

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext
import os
from dotenv import load_dotenv

load_dotenv()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "hris_ai_database")


async def deep_debug():
    """Comprehensive authentication debug"""
    
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]
    
    print("=" * 80)
    print("   DEEP AUTHENTICATION DEBUG")
    print("=" * 80)
    
    try:
        # Get the actual user from database
        print("\n1️⃣  Fetching user from database...")
        user = await db.users.find_one({"email": "admin@dacode.ai"})
        
        if not user:
            print("   ❌ User not found!")
            client.close()
            return
        
        print(f"   ✅ User found!")
        print(f"\n   📋 User Details:")
        print(f"      _id: {user.get('_id')}")
        print(f"      id: {user.get('id')}")
        print(f"      email: {user.get('email')}")
        print(f"      full_name: {user.get('full_name')}")
        print(f"      role: {user.get('role')}")
        print(f"      is_active: {user.get('is_active')}")
        
        # Check password hash
        print(f"\n2️⃣  Checking password hash...")
        stored_hash = user.get("hashed_password", "")
        
        if not stored_hash:
            print(f"   ❌ No password hash in database!")
        else:
            print(f"   ✅ Hash exists")
            print(f"      Length: {len(stored_hash)} characters")
            print(f"      First 60 chars: {stored_hash[:60]}")
            print(f"      Starts with $2b$: {stored_hash.startswith('$2b$')}")
        
        # Test multiple passwords
        print(f"\n3️⃣  Testing passwords...")
        test_passwords = ["admin123", "Admin123", "admin@123", "password123"]
        
        for pwd in test_passwords:
            try:
                is_valid = pwd_context.verify(pwd, stored_hash)
                status = "✅ MATCH!" if is_valid else "❌ No match"
                print(f"      {pwd:<20} {status}")
                
                if is_valid:
                    print(f"\n   🎉 FOUND WORKING PASSWORD: {pwd}")
                    break
            except Exception as e:
                print(f"      {pwd:<20} ❌ Error: {e}")
        
        # Generate new hash for admin123
        print(f"\n4️⃣  Generating fresh hash for 'admin123'...")
        new_hash = pwd_context.hash("admin123")
        print(f"      New hash: {new_hash[:60]}...")
        
        # Test the new hash
        test_new = pwd_context.verify("admin123", new_hash)
        print(f"      Test new hash: {'✅ Valid' if test_new else '❌ Invalid'}")
        
        # Update database
        print(f"\n5️⃣  Updating database with fresh hash...")
        
        result = await db.users.update_one(
            {"email": "admin@rayfala.ai"},
            {
                "$set": {
                    "hashed_password": new_hash,
                    "is_active": True
                }
            }
        )
        
        print(f"      Modified count: {result.modified_count}")
        
        if result.modified_count > 0:
            print(f"      ✅ Database updated!")
            
            # Verify update
            updated_user = await db.users.find_one({"email": "admin@rayfala.ai"})
            final_test = pwd_context.verify("admin123", updated_user["hashed_password"])
            
            print(f"\n6️⃣  Final verification...")
            print(f"      Password 'admin123': {'✅ WORKS!' if final_test else '❌ Failed'}")
        
        # Test authentication flow
        print(f"\n7️⃣  Simulating authentication flow...")
        
        # Find user
        auth_user = await db.users.find_one({"email": "admin@rayfala.ai"})
        
        if not auth_user:
            print(f"      ❌ User lookup failed")
        else:
            print(f"      ✅ User found: {auth_user['email']}")
            
            # Verify password
            auth_hash = auth_user.get("hashed_password", "")
            auth_test = pwd_context.verify("admin123", auth_hash)
            
            print(f"      ✅ Password verify: {auth_test}")
            
            # Check active status
            is_active = auth_user.get("is_active", False)
            print(f"      ✅ Is active: {is_active}")
            
            if auth_test and is_active:
                print(f"\n   🎉🎉🎉 AUTHENTICATION SHOULD WORK! 🎉🎉🎉")
                print(f"\n   📋 Login Credentials:")
                print(f"      Email: admin@rayfala.ai")
                print(f"      Password: admin123")
            else:
                print(f"\n   ❌ Authentication would fail")
                if not auth_test:
                    print(f"      Reason: Password verification failed")
                if not is_active:
                    print(f"      Reason: User is not active")
        
        print(f"\n" + "=" * 80)
        print(f"   TEST LOGIN COMMAND")
        print(f"=" * 80)
        print(f"\n   curl -X POST http://localhost:8001/api/auth/login \\")
        print(f"     -H 'Content-Type: application/json' \\")
        print(f"     -d '{{\"email\":\"admin@rayfala.ai\",\"password\":\"admin123\"}}'")
        print(f"\n" + "=" * 80)
    
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(deep_debug())