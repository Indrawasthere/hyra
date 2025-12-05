"""
Script to create admin user in database
Run this script once to create the initial admin account
"""

import asyncio
import os
import uuid
from datetime import datetime, timezone

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext

# Load environment
load_dotenv()

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Database config
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "hris_ai_database")


async def create_admin_user():
    """Create admin user in database"""

    # Connect to database
    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]

    try:
        # Check if admin already exists
        existing_admin = await db.users.find_one({"email": "admin@dacode.ai"})

        if existing_admin:
            print("❌ Admin user already exists!")
            print(f"   Email: {existing_admin['email']}")
            print(f"   Name: {existing_admin['full_name']}")
            return

        # Create admin user
        admin_password = "admin123"  # Change this in production!
        hashed_password = pwd_context.hash(admin_password)

        admin_user = {
            "id": str(uuid.uuid4()),
            "email": "admin@dacode.ai",
            "full_name": "System Administrator",
            "role": "admin",
            "employee_id": None,
            "hashed_password": hashed_password,
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "last_login": None,
        }

        # Insert into database
        result = await db.users.insert_one(admin_user)

        if result.acknowledged:
            print("✅ Admin user created successfully!")
            print("\n📋 Login Credentials:")
            print(f"   Email: admin@dacode.ai")
            print(f"   Password: {admin_password}")
            print(f"\n⚠️  IMPORTANT: Change this password after first login!")
        else:
            print("❌ Failed to create admin user")

    except Exception as e:
        print(f"❌ Error creating admin user: {e}")

    finally:
        client.close()


async def create_test_users():
    """Create additional test users for different roles"""

    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]

    try:
        test_users = [
            {
                "email": "hr@dacode.ai",
                "password": "hr123456",
                "full_name": "HR Manager",
                "role": "hr",
            },
            {
                "email": "manager@dacode.ai",
                "password": "manager123",
                "full_name": "Department Manager",
                "role": "manager",
            },
            {
                "email": "employee@dacode.ai",
                "password": "employee123",
                "full_name": "Test Employee",
                "role": "employee",
            },
        ]

        print("\n🔄 Creating test users...")

        for user_data in test_users:
            # Check if user exists
            existing = await db.users.find_one({"email": user_data["email"]})

            if existing:
                print(f"⏭️  Skipping {user_data['email']} - already exists")
                continue

            # Create user
            user = {
                "id": str(uuid.uuid4()),
                "email": user_data["email"],
                "full_name": user_data["full_name"],
                "role": user_data["role"],
                "employee_id": None,
                "hashed_password": pwd_context.hash(user_data["password"]),
                "is_active": True,
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
                "last_login": None,
            }

            result = await db.users.insert_one(user)

            if result.acknowledged:
                print(f"✅ Created {user_data['role']}: {user_data['email']}")
            else:
                print(f"❌ Failed to create {user_data['email']}")

        print("\n📋 Test User Credentials:")
        print("   HR:       hr@dacode.ai / hr123456")
        print("   Manager:  manager@dacode.ai / manager123")
        print("   Employee: employee@dacode.ai / employee123")

    except Exception as e:
        print(f"❌ Error creating test users: {e}")

    finally:
        client.close()


async def list_all_users():
    """List all users in database"""

    client = AsyncIOMotorClient(MONGO_URL)
    db = client[DB_NAME]

    try:
        print("\n👥 Current Users in Database:")
        print("=" * 70)

        users_cursor = db.users.find({})
        users = await users_cursor.to_list(length=100)

        if not users:
            print("   No users found in database")
        else:
            for user in users:
                status = "🟢 Active" if user.get("is_active") else "🔴 Inactive"
                print(f"\n   {status}")
                print(f"   Email: {user.get('email')}")
                print(f"   Name: {user.get('full_name')}")
                print(f"   Role: {user.get('role', 'N/A').upper()}")
                print(f"   Created: {user.get('created_at', 'N/A')}")
                print(f"   Last Login: {user.get('last_login', 'Never')}")
                print("   " + "-" * 66)

        print(f"\n   Total Users: {len(users)}")

    except Exception as e:
        print(f"❌ Error listing users: {e}")

    finally:
        client.close()


async def main():
    """Main function"""
    print("=" * 70)
    print("   HRIS User Management Script")
    print("=" * 70)

    # Create admin user
    await create_admin_user()

    # Create test users
    await create_test_users()

    # List all users
    await list_all_users()

    print("\n" + "=" * 70)
    print("   Setup Complete! 🎉")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
