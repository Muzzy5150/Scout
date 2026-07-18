from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"

class Region(str, Enum):
    SF = "San Francisco"
    LA = "Los Angeles"
    SACRAMENTO = "Sacramento"

class AdminStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"

# Admin Models
class AdminBase(BaseModel):
    email: EmailStr
    full_name: str
    role: UserRole = UserRole.ADMIN

class AdminCreate(AdminBase):
    password: str

class AdminUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    status: Optional[AdminStatus] = None

class AdminInDB(AdminBase):
    id: str = Field(alias="_id")
    password: str
    status: AdminStatus = AdminStatus.ACTIVE
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_login: Optional[datetime] = None
    
    class Config:
        populate_by_name = True

class AdminResponse(AdminBase):
    id: str
    status: AdminStatus
    created_at: datetime
    last_login: Optional[datetime] = None
    
    class Config:
        populate_by_name = True

# User Models
class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    address: Optional[str] = None

class UserCreate(UserBase):
    password: str
    region: Optional[str] = None  # Accept any string, will be normalized in routes

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    region: Optional[str] = None  # Accept any string, will be normalized in routes
    status: Optional[AdminStatus] = None
    password: Optional[str] = None  # Allow admin to change user password

class UserResponse(UserBase):
    id: str
    region: Optional[Region] = None  # Accept any string value (backward compatibility)
    status: AdminStatus
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_login: Optional[datetime] = None
    
    class Config:
        populate_by_name = True

# Auth Models
class Token(BaseModel):
    access_token: str
    token_type: str
    id: str
    name: str
    role: str
    region: Optional[str] = None

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None
    region: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

# Demo Request Models
class DemoRequestCreate(BaseModel):
    full_name: str
    email: EmailStr
    company: Optional[str] = None
    preferred_date: Optional[str] = None
    preferred_time: Optional[str] = None
    timezone: Optional[str] = None
    message: Optional[str] = None

class DemoRequestResponse(BaseModel):
    id: str = Field(alias="_id")
    full_name: str
    email: EmailStr
    company: Optional[str] = None
    preferred_date: Optional[str] = None
    preferred_time: Optional[str] = None
    timezone: Optional[str] = None
    message: Optional[str] = None
    status: str = "pending"
    created_at: datetime
    
    class Config:
        populate_by_name = True

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str

# Pagination
class PaginationParams(BaseModel):
    page: int = Field(1, ge=1)
    limit: int = Field(10, ge=1, le=100)
    
class PaginatedResponse(BaseModel):
    items: List
    total: int
    page: int
    limit: int
    pages: int
