"""
Authentication Routes for HRIS API
Handles login, register, token refresh, and user management
"""

from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from auth import (
    UserCreate,
    UserLogin,
    UserResponse,
    Token,
    TokenData,
    UserInDB,
    authenticate_user,
    register_user,
    create_token_pair,
    decode_token,
    get_current_active_user,
    require_role,
    UserRole,
    TokenType
)

# Create router without prefix - akan ditambahkan di server.py
auth_router = APIRouter(tags=["Authentication"])

logger = logging.getLogger(__name__)


# Dependency to get database (will be injected from main app)
async def get_db():
    """This will be overridden in main server.py"""
    pass


@auth_router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_create: UserCreate,
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    """
    Register a new user account
    
    - **email**: Valid email address (must be unique)
    - **password**: Minimum 8 characters
    - **full_name**: User's full name
    - **role**: User role (admin, manager, hr, employee)
    - **employee_id**: Optional - link to existing employee record
    """
    try:
        user = await register_user(db, user_create)
        
        # Return user without password
        return UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            employee_id=user.employee_id,
            is_active=user.is_active,
            created_at=user.created_at,
            last_login=user.last_login
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during registration: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during registration"
        )


@auth_router.post("/login", response_model=Token)
async def login(
    user_login: UserLogin,
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    """
    Login with email and password
    
    Returns JWT access token and refresh token
    """
    try:
        # Authenticate user
        user = await authenticate_user(db, user_login.email, user_login.password)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Update last login time
        await db.users.update_one(
            {"id": user.id},
            {"$set": {"last_login": datetime.now(timezone.utc)}}
        )
        
        # Create token pair
        tokens = create_token_pair(user)
        
        logger.info(f"User {user.email} logged in successfully")
        
        return tokens
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during login: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during login"
        )


@auth_router.post("/refresh", response_model=Token)
async def refresh_token(
    refresh_token: str,
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    """
    Refresh access token using refresh token
    
    Returns new access token and refresh token pair
    """
    try:
        # Decode refresh token
        token_data = decode_token(refresh_token)
        
        # Verify it's a refresh token
        if token_data.token_type != TokenType.REFRESH:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type"
            )
        
        # Get user from database
        user_doc = await db.users.find_one({"id": token_data.user_id})
        
        if not user_doc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        user = UserInDB(**user_doc)
        
        # Check if user is still active
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User account is disabled"
            )
        
        # Create new token pair
        tokens = create_token_pair(user)
        
        return tokens
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during token refresh: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during token refresh"
        )


@auth_router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: TokenData = Depends(get_current_active_user),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    """
    Get current authenticated user information
    
    Requires valid JWT token in Authorization header
    """
    try:
        # Get full user details from database
        user_doc = await db.users.find_one({"id": current_user.user_id})
        
        if not user_doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        user = UserInDB(**user_doc)
        
        return UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            employee_id=user.employee_id,
            is_active=user.is_active,
            created_at=user.created_at,
            last_login=user.last_login
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching user info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while fetching user information"
        )


@auth_router.post("/logout")
async def logout(
    current_user: TokenData = Depends(get_current_active_user)
):
    """
    Logout current user
    
    Note: JWT tokens are stateless, so actual invalidation happens on client side
    This endpoint is mainly for logging purposes
    """
    logger.info(f"User {current_user.email} logged out")
    
    return {
        "message": "Logged out successfully",
        "detail": "Please remove the token from client storage"
    }


@auth_router.get("/users", response_model=list[UserResponse])
async def list_users(
    skip: int = 0,
    limit: int = 100,
    current_user: TokenData = Depends(require_role([UserRole.ADMIN, UserRole.HR])),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    """
    List all users (Admin and HR only)
    
    Requires admin or HR role
    """
    try:
        users_cursor = db.users.find({}).skip(skip).limit(limit)
        users = await users_cursor.to_list(length=limit)
        
        return [
            UserResponse(
                id=user["id"],
                email=user["email"],
                full_name=user["full_name"],
                role=UserRole(user["role"]),
                employee_id=user.get("employee_id"),
                is_active=user["is_active"],
                created_at=user["created_at"],
                last_login=user.get("last_login")
            )
            for user in users
        ]
    
    except Exception as e:
        logger.error(f"Error listing users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while fetching users"
        )


@auth_router.put("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: str,
    current_user: TokenData = Depends(require_role([UserRole.ADMIN])),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    """
    Deactivate a user account (Admin only)
    
    Requires admin role
    """
    try:
        # Prevent self-deactivation
        if user_id == current_user.user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot deactivate your own account"
            )
        
        result = await db.users.update_one(
            {"id": user_id},
            {"$set": {"is_active": False, "updated_at": datetime.now(timezone.utc)}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        logger.info(f"User {user_id} deactivated by {current_user.email}")
        
        return {
            "message": "User deactivated successfully",
            "user_id": user_id
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deactivating user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while deactivating user"
        )


@auth_router.put("/users/{user_id}/activate")
async def activate_user(
    user_id: str,
    current_user: TokenData = Depends(require_role([UserRole.ADMIN])),
    db: AsyncIOMotorDatabase = Depends(get_db)
):
    """
    Activate a user account (Admin only)
    
    Requires admin role
    """
    try:
        result = await db.users.update_one(
            {"id": user_id},
            {"$set": {"is_active": True, "updated_at": datetime.now(timezone.utc)}}
        )
        
        if result.modified_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        logger.info(f"User {user_id} activated by {current_user.email}")
        
        return {
            "message": "User activated successfully",
            "user_id": user_id
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error activating user: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while activating user"
        )