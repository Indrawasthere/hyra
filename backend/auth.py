"""
Authentication Module for HRIS AI Integration
Handles JWT token generation, validation, and password hashing
"""

import os
import uuid
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, Optional, Union

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, EmailStr, Field, validator

# JWT Configuration
SECRET_KEY = os.getenv(
    "JWT_SECRET_KEY", "725bd14e8912fe798551c588a1272c7d16556023897dd88af956aeef0c8f94a0"
)
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# HTTP Bearer for token authentication
security = HTTPBearer()


class UserRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    EMPLOYEE = "employee"
    HR = "hr"


class TokenType(str, Enum):
    ACCESS = "access"
    REFRESH = "refresh"


# Pydantic Models
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str
    role: UserRole = UserRole.EMPLOYEE
    employee_id: Optional[str] = None

    @validator("password")
    def password_complexity(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not any(char.isdigit() for char in v):
            raise ValueError("Password must contain at least one number")
        if not any(char.isalpha() for char in v):
            raise ValueError("Password must contain at least one letter")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserInDB(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: UserRole
    employee_id: Optional[str] = None
    hashed_password: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_login: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: UserRole
    employee_id: Optional[str] = None
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenData(BaseModel):
    user_id: str
    email: str
    role: UserRole
    token_type: TokenType
    exp: Optional[datetime] = None


# Password utilities
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception as e:
        # Log error in production
        return False


def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)


# JWT Token utilities
def create_access_token(
    data: Dict[str, Any], expires_delta: Optional[timedelta] = None
) -> str:
    """Create JWT access token"""
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=ACCESS_TOKEN_EXPIRE_MINUTES
        )

    to_encode.update(
        {
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "type": TokenType.ACCESS.value,
        }
    )

    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def create_refresh_token(data: Dict[str, Any]) -> str:
    """Create JWT refresh token"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    to_encode.update(
        {
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "type": TokenType.REFRESH.value,
        }
    )

    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> TokenData:
    """Decode and validate JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

        user_id: str = payload.get("sub")
        email: str = payload.get("email")
        role: str = payload.get("role")
        token_type: str = payload.get("type")
        exp: Optional[datetime] = None

        if "exp" in payload:
            exp = datetime.fromtimestamp(payload["exp"], timezone.utc)

        if not all([user_id, email, role, token_type]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload"
            )

        return TokenData(
            user_id=user_id,
            email=email,
            role=UserRole(role),
            token_type=TokenType(token_type),
            exp=exp,
        )

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except (JWTError, ValueError) as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


# Dependency functions
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> TokenData:
    """
    Dependency to get current authenticated user from JWT token
    """
    token = credentials.credentials
    return decode_token(token)


async def get_current_active_user(
    current_user: TokenData = Depends(get_current_user),
) -> TokenData:
    """Dependency to ensure user is active"""
    # Note: In routes, we'll verify user status from database
    # This just ensures token is valid and is an access token
    if current_user.token_type != TokenType.ACCESS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type"
        )
    return current_user


def require_role(required_roles: list[UserRole]):
    """
    Dependency factory to check if user has required role
    Usage: Depends(require_role([UserRole.ADMIN, UserRole.HR]))
    """

    async def role_checker(current_user: TokenData = Depends(get_current_active_user)):
        if current_user.role not in required_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {[r.value for r in required_roles]}",
            )
        return current_user

    return role_checker


# Helper function to create token pair
def create_token_pair(user: Union[UserInDB, Dict[str, Any]]) -> Token:
    """Create both access and refresh tokens for a user"""
    if isinstance(user, UserInDB):
        token_data = {"sub": user.id, "email": user.email, "role": user.role.value}
    elif isinstance(user, dict):
        token_data = {
            "sub": user.get("id"),
            "email": user.get("email"),
            "role": user.get("role"),
        }
        # Validate required fields
        if not all([token_data["sub"], token_data["email"], token_data["role"]]):
            raise ValueError("User dictionary must contain id, email, and role")
    else:
        raise TypeError("User must be UserInDB or dict")

    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,  # in seconds
    )


# Authentication functions
async def authenticate_user(db, email: str, password: str) -> Optional[UserInDB]:
    """
    Authenticate user with email and password
    Returns UserInDB if successful, None if failed
    """
    try:
        # Find user by email
        user_doc = await db.users.find_one({"email": email.lower()})

        if not user_doc:
            return None

        # Verify password
        if not verify_password(password, user_doc.get("hashed_password", "")):
            return None

        # Create UserInDB instance
        user = UserInDB(**user_doc)

        # Check if user is active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="User account is disabled"
            )

        return user

    except HTTPException:
        raise
    except Exception as e:
        # Log the error
        print(f"Authentication error: {e}")
        return None


async def register_user(db, user_create: UserCreate) -> UserInDB:
    """
    Register a new user
    """
    try:
        # Normalize email
        email = user_create.email.lower()

        # Check if email already exists
        existing_user = await db.users.find_one({"email": email})
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered",
            )

        # If employee_id is provided, verify employee exists
        if user_create.employee_id:
            employee = await db.employees.find_one({"id": user_create.employee_id})
            if not employee:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found"
                )

            # Check if employee already has a user account
            existing_user_with_employee = await db.users.find_one(
                {"employee_id": user_create.employee_id}
            )
            if existing_user_with_employee:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This employee already has a user account",
                )

        # Create user
        user_dict = {
            "id": str(uuid.uuid4()),
            "email": email,
            "full_name": user_create.full_name,
            "role": user_create.role,
            "employee_id": user_create.employee_id,
            "hashed_password": get_password_hash(user_create.password),
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "last_login": None,
        }

        # Insert into database
        result = await db.users.insert_one(user_dict)

        if not result.acknowledged:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create user",
            )

        return UserInDB(**user_dict)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during registration: {str(e)}",
        )


# Additional utility functions
def is_token_expired(token_data: TokenData) -> bool:
    """Check if token is expired"""
    if token_data.exp is None:
        return False
    return token_data.exp < datetime.now(timezone.utc)


async def get_user_by_id(db, user_id: str) -> Optional[UserInDB]:
    """Get user by ID"""
    user_doc = await db.users.find_one({"id": user_id})
    if user_doc:
        return UserInDB(**user_doc)
    return None


async def get_user_by_email(db, email: str) -> Optional[UserInDB]:
    """Get user by email"""
    user_doc = await db.users.find_one({"email": email.lower()})
    if user_doc:
        return UserInDB(**user_doc)
    return None


async def update_user_last_login(db, user_id: str) -> None:
    """Update user's last login timestamp"""
    await db.users.update_one(
        {"id": user_id},
        {
            "$set": {
                "last_login": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
            }
        },
    )
