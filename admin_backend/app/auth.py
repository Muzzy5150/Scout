from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import get_settings
from app.models import TokenData, UserRole
from app.database import admins_collection

settings = get_settings()
security = HTTPBearer()

def verify_password(plain_password: str, password: str) -> bool:
    """Verify a plain password against a hashed password"""
    return bcrypt.checkpw(plain_password.encode('utf-8'), password.encode('utf-8'))

def get_password_hash(password: str) -> str:
    """Hash a password"""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Create a JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc).replace(tzinfo=None) + expires_delta
    else:
        expire = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current authenticated user from JWT token (admin or user)"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        token = credentials.credentials
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        role: str = payload.get("role")
        region: str = payload.get("region")
        
        print(f"🔐 JWT Token decoded: email={email}, role={role}, region={region}")
        
        if email is None:
            raise credentials_exception
            
        token_data = TokenData(email=email, role=role, region=region)
    except JWTError:
        raise credentials_exception
    
    # Try to find admin first
    from app.database import users_collection
    user = admins_collection.find_one({"email": token_data.email})
    print(f"🔍 Admin lookup for {token_data.email}: {bool(user)}")
    
    # If not admin, try users
    if not user:
        user = users_collection.find_one({"email": token_data.email})
        print(f"🔍 User lookup for {token_data.email}: {bool(user)}")
    
    if user is None:
        print(f"❌ User not found in either collection: {token_data.email}")
        raise credentials_exception
        
    # Check if account is active
    if user.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is not active"
        )
    
    print(f"✅ Found user: {user.get('full_name')}, role_in_db={user.get('role')}, token_role={token_data.role}")

    # Always trust the role stored in the database over the JWT claim.
    # A stale or tampered token cannot elevate privileges this way.
    if not user.get("role"):
        user["role"] = token_data.role  # fallback only when DB field is missing

    # Region comes from the token (set at login time) since it is not always on the DB record
    if token_data.region is not None:
        user["region"] = token_data.region

    print(f"✅ Returning user with role={user.get('role')}, region={user.get('region')}")
    
    return user

async def get_current_active_admin(current_user: dict = Depends(get_current_user)):
    """Ensure user is an active admin"""
    if current_user.get("status") != "active":
        raise HTTPException(status_code=400, detail="Inactive admin")
    return current_user

def check_admin_permission(required_role: UserRole):
    """Check if admin has required permission level"""
    role_hierarchy = {
        UserRole.ADMIN: 2,
        UserRole.USER: 1
    }
    
    async def permission_checker(current_admin: dict = Depends(get_current_user)):
        admin_role = current_admin.get("role", UserRole.USER)
        
        if role_hierarchy.get(admin_role, 0) < role_hierarchy.get(required_role, 0):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {required_role}"
            )
        return current_admin
    
    return permission_checker
