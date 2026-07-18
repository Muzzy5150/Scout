from fastapi import APIRouter, Depends, HTTPException, status, Header
from datetime import datetime, timedelta, timezone
from app.models import LoginRequest, Token, AdminResponse, ChangePasswordRequest, UserRole
from app.database import admins_collection, users_collection
from app.auth import (
    get_password_hash, 
    verify_password, 
    create_access_token, 
    get_current_user,
    check_admin_permission
)
from app.config import get_settings

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()

@router.post("/login", response_model=Token)
async def login(login_data: LoginRequest):
    """
    Login and get access token (admin or user)
    """
    # Check admin first
    user = admins_collection.find_one({"email": login_data.email})
    
    # If not admin, check users
    if not user:
        user = users_collection.find_one({"email": login_data.email})
    
    if not user or not verify_password(login_data.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check if account is active
    if user.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is {user.get('status')}"
        )
    
    # Determine role (handle null/None case)
    role = user.get("role") or "user"  # If role is None or missing, default to "user"
    
    # Update last login
    collection = admins_collection if role == "admin" else users_collection
    collection.update_one(
        {"_id": user["_id"]},
        {"$set": {"last_login": datetime.now(timezone.utc).replace(tzinfo=None)}}
    )
    
    # Create access token
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={
            "sub": user["email"], 
            "role": role,
            "region": user.get("region")
        },
        expires_delta=access_token_expires
    )

    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "id": str(user["_id"]),
        "name": user["full_name"],
        "role": role,
        "region": user.get("region")
    }

@router.get("/me", response_model=AdminResponse)
async def get_current_admin_info(current_admin: dict = Depends(get_current_user)):
    """
    Get current logged-in admin information
    """
    current_admin["id"] = str(current_admin.pop("_id"))
    return AdminResponse(**current_admin)

@router.post("/change-password")
async def change_password(
    password_data: ChangePasswordRequest,
    current_admin: dict = Depends(get_current_user)
):
    """
    Change current admin's password
    """
    # Verify current password
    if not verify_password(password_data.old_password, current_admin["password"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect current password"
        )
    
    # Update password
    new_hashed_password = get_password_hash(password_data.new_password)
    admins_collection.update_one(
        {"_id": current_admin["_id"]},
        {
            "$set": {
                "password": new_hashed_password,
                "updated_at": datetime.now(timezone.utc).replace(tzinfo=None)
            }
        }
    )
    
    return {"message": "Password changed successfully"}

@router.get("/debug/account/{email}")
async def debug_account(email: str, current_user: dict = Depends(check_admin_permission(UserRole.ADMIN))):
    """
    DEBUG: Check where an email account is stored (Admin only)
    """
    admin = admins_collection.find_one({"email": email})
    user = users_collection.find_one({"email": email})
    
    result = {
        "email": email,
        "in_admins": bool(admin),
        "in_users": bool(user)
    }
    
    if admin:
        result["admin_data"] = {
            "id": str(admin["_id"]),
            "full_name": admin.get("full_name"),
            "role": admin.get("role"),
            "region": admin.get("region")
        }
    
    if user:
        result["user_data"] = {
            "id": str(user["_id"]),
            "full_name": user.get("full_name"),
            "role": user.get("role"),
            "region": user.get("region")
        }
    
    return result

@router.post("/debug/fix-null-roles")
async def fix_null_roles(current_user: dict = Depends(check_admin_permission(UserRole.ADMIN))):
    """
    DEBUG: Fix all users with null or missing role (Admin only)
    """
    result = users_collection.update_many(
        {"$or": [{"role": None}, {"role": {"$exists": False}}]},
        {"$set": {"role": "user"}}
    )
    
    return {
        "message": "Fixed null roles",
        "modified_count": result.modified_count
    }

@router.post("/debug/list-all-accounts")
async def list_all_accounts(current_user: dict = Depends(check_admin_permission(UserRole.ADMIN))):
    """
    DEBUG: List all admin and user accounts in database (Admin only)
    """
    admins = list(admins_collection.find({}, {"_id": 1, "email": 1, "full_name": 1, "role": 1}))
    users = list(users_collection.find({}, {"_id": 1, "email": 1, "full_name": 1, "role": 1, "region": 1}))
    
    return {
        "admins": [{"id": str(a["_id"]), "email": a["email"], "name": a["full_name"], "role": a["role"]} for a in admins],
        "users": [{"id": str(u["_id"]), "email": u["email"], "name": u["full_name"], "role": u["role"], "region": u.get("region")} for u in users]
    }

@router.post("/debug/verify-token")
async def debug_verify_token(authorization: str = Header(None), current_user: dict = Depends(check_admin_permission(UserRole.ADMIN))):
    """
    DEBUG: Verify what's in a JWT token and how it's decoded (Admin only)
    """
    if not authorization:
        return {"error": "No authorization header provided"}
    
    # Extract token from "Bearer <token>"
    if authorization.startswith("Bearer "):
        token = authorization[7:]
    else:
        token = authorization
    
    try:
        from app.config import get_settings
        settings = get_settings()
        from jose import jwt
        
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        
        email = payload.get("sub")
        role = payload.get("role")
        region = payload.get("region")
        
        # Now check what's in the database
        admin_user = admins_collection.find_one({"email": email})
        regular_user = users_collection.find_one({"email": email})
        
        return {
            "token_data": {
                "email": email,
                "role": role,
                "region": region
            },
            "database_lookup": {
                "email": email,
                "in_admins": bool(admin_user),
                "in_users": bool(regular_user),
                "admin_user": {
                    "id": str(admin_user["_id"]) if admin_user else None,
                    "full_name": admin_user.get("full_name") if admin_user else None,
                    "role": admin_user.get("role") if admin_user else None
                } if admin_user else None,
                "regular_user": {
                    "id": str(regular_user["_id"]) if regular_user else None,
                    "full_name": regular_user.get("full_name") if regular_user else None,
                    "role": regular_user.get("role") if regular_user else None
                } if regular_user else None
            }
        }
    except Exception as e:
        return {"error": str(e)}
