import logging
from fastapi import APIRouter, Depends, HTTPException, status, Query
from datetime import datetime, timezone
from app.models import UserCreate, UserUpdate, UserResponse, UserRole, AdminStatus, Region

logger = logging.getLogger(__name__)
from app.database import users_collection
from app.auth import get_password_hash, get_current_user, check_admin_permission
from bson import ObjectId
from typing import Optional, List
from math import ceil

router = APIRouter(prefix="/users", tags=["User Management"])

# Helper function to normalize region names to enum values
def normalize_region(region: Optional[str]) -> Optional[str]:
    """Convert region names to enum values"""
    if not region:
        return None
    
    # Map various formats to the enum values
    region_map = {
        "San Francisco": "San Francisco",
        "Los Angeles": "Los Angeles",
        "Sacramento": "Sacramento",
        "SF": "San Francisco",
        "LA": "Los Angeles",
    }
    
    return region_map.get(region, region)

@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user: UserCreate,
    current_admin: dict = Depends(check_admin_permission(UserRole.ADMIN))
):
    """
    Create a new user (Admin only)
    """
    # Validate region is provided
    if not user.region:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Region is required"
        )
    
    # Check if user already exists
    if users_collection.find_one({"email": user.email}):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Normalize region
    normalized_region = normalize_region(user.region)
    
    # Check if region is already assigned (one user per region)
    if normalized_region and users_collection.find_one({"region": normalized_region}):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Region {normalized_region} is already assigned to another user"
        )
    
    # Create new user
    user_dict = user.dict()
    user_dict["region"] = normalized_region  # Store normalized region
    user_dict["password"] = get_password_hash(user_dict.pop("password"))
    user_dict["status"] = AdminStatus.ACTIVE
    user_dict["created_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    user_dict["updated_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    user_dict["last_login"] = None
    
    result = users_collection.insert_one(user_dict)
    
    # Fetch and return created user
    created_user = users_collection.find_one({"_id": result.inserted_id})
    created_user["id"] = str(created_user.pop("_id"))
    created_user.pop("password", None)
    
    return UserResponse(**created_user)

@router.get("/")
async def list_users(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    status: Optional[AdminStatus] = None,
    search: Optional[str] = None,
    current_admin: dict = Depends(check_admin_permission(UserRole.ADMIN))
):
    """
    List all users with pagination and filters (Admin only)
    """
    # Build query
    query = {}
    if status:
        query["status"] = status
    if search:
        query["$or"] = [
            {"email": {"$regex": search, "$options": "i"}},
            {"full_name": {"$regex": search, "$options": "i"}},
            {"phone": {"$regex": search, "$options": "i"}}
        ]
    
    # Get total count
    total = users_collection.count_documents(query)
    
    # Get paginated results
    skip = (page - 1) * limit
    users = list(users_collection.find(query).skip(skip).limit(limit).sort("created_at", -1))
    
    # Convert ObjectId to string and remove password
    items = []
    for user in users:
        user["id"] = str(user.pop("_id"))
        user.pop("password", None)
        items.append(UserResponse(**user))
    
    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": ceil(total / limit) if total > 0 else 1
    }

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    current_admin: dict = Depends(check_admin_permission(UserRole.ADMIN))
):
    """
    Get user by ID (Admin only)
    """
    try:
        user = users_collection.find_one({"_id": ObjectId(user_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user["id"] = str(user.pop("_id"))
    user.pop("password", None)
    
    return UserResponse(**user)

@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_update: UserUpdate,
    current_admin: dict = Depends(check_admin_permission(UserRole.ADMIN))
):
    """
    Update user (Admin only)
    """
    try:
        user = users_collection.find_one({"_id": ObjectId(user_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Build update dict (only include fields that were provided)
    update_data = {k: v for k, v in user_update.dict(exclude_unset=True).items() if v is not None}
    
    # Handle password field - only update if a non-empty password is provided
    if "password" in update_data:
        if update_data["password"] and update_data["password"].strip():
            # Hash the new password
            update_data["password"] = get_password_hash(update_data["password"])
        else:
            # Remove password from update if empty - keep existing password
            del update_data["password"]
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    # Check for duplicate email if updating
    if "email" in update_data:
        existing = users_collection.find_one({"email": update_data["email"], "_id": {"$ne": ObjectId(user_id)}})
        if existing:
            raise HTTPException(status_code=400, detail="Email already in use")
    
    # Normalize region if updating
    if "region" in update_data and update_data["region"]:
        normalized_region = normalize_region(update_data["region"])
        update_data["region"] = normalized_region
        
        # Check for duplicate region if updating
        existing = users_collection.find_one({"region": normalized_region, "_id": {"$ne": ObjectId(user_id)}})
        if existing:
            raise HTTPException(status_code=400, detail=f"Region {normalized_region} is already assigned to another user")
    
    update_data["updated_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    
    # Update user
    users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": update_data}
    )
    
    # Get updated user
    updated_user = users_collection.find_one({"_id": ObjectId(user_id)})
    updated_user["id"] = str(updated_user.pop("_id"))
    updated_user.pop("password", None)
    
    return UserResponse(**updated_user)

@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    current_admin: dict = Depends(check_admin_permission(UserRole.ADMIN))
):
    """
    Delete user (Admin only)
    """
    try:
        user = users_collection.find_one({"_id": ObjectId(user_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Delete user
    users_collection.delete_one({"_id": ObjectId(user_id)})
    
    return {"message": "User deleted successfully"}

@router.patch("/{user_id}/status")
async def update_user_status(
    user_id: str,
    new_status: AdminStatus,
    current_admin: dict = Depends(check_admin_permission(UserRole.ADMIN))
):
    """
    Update user status (Admin only)
    """
    try:
        user = users_collection.find_one({"_id": ObjectId(user_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user ID")
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Update status
    users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"status": new_status, "updated_at": datetime.now(timezone.utc).replace(tzinfo=None)}}
    )
    
    return {"message": f"User status updated to {new_status}"}
