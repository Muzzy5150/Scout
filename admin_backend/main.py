from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.database import db, admins_collection, users_collection
from app.config import get_settings
from app.routes_auth import router as auth_router
from app.routes_users import router as users_router
from app.routes_data import router as data_router
from app.routes_parts import router as parts_router
from app.routes_demo import router as demo_router
from app.auth import get_password_hash
from datetime import datetime, timezone

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup and shutdown events
    """
    # Startup: Create single admin if doesn't exist
    existing_admin = admins_collection.find_one({"email": settings.SUPER_ADMIN_EMAIL})
    
    if not existing_admin:
        admin = {
            "email": settings.SUPER_ADMIN_EMAIL,
            "full_name": "Administrator",
            "password": get_password_hash(settings.SUPER_ADMIN_PASSWORD),
            "role": "admin",
            "status": "active",
            "created_at": datetime.now(timezone.utc).replace(tzinfo=None),
            "last_login": None
        }
        admins_collection.insert_one(admin)
        print(f"[OK] Single admin created: {settings.SUPER_ADMIN_EMAIL}")
    else:
        print(f"[INFO] Admin already exists: {settings.SUPER_ADMIN_EMAIL}")
    
    # Fix users with null or missing role
    users_result = users_collection.update_many(
        {"$or": [{"role": None}, {"role": {"$exists": False}}]},
        {"$set": {"role": "user"}}
    )
    if users_result.modified_count > 0:
        print(f"[OK] Fixed {users_result.modified_count} user records with role='user'")
    
    yield
    
    # Shutdown
    print("Shutting down...")

# Create FastAPI app
_dev_mode = settings.ENVIRONMENT.lower() != "production"
app = FastAPI(
    title="Admin & User Management API",
    description="Single admin can manage users",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if _dev_mode else None,
    redoc_url="/redoc" if _dev_mode else None,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://buysellos.com", "http://buysellos.com", "http://localhost:5173","http://localhost:5001"],  # Update this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
# Note: No /api/admin prefix here because nginx already strips it
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(data_router)
app.include_router(parts_router)
app.include_router(demo_router)  # Demo requests

@app.get("/")
async def root():
    """
    Root endpoint
    """
    return {
        "message": "Admin Management API",
        "version": "1.0.0",
        "docs": "/docs",
        "redoc": "/redoc"
    }

@app.get("/health")
async def health():
    """
    Health check endpoint
    """
    try:
        # Test database connection
        db.command("ping")
        return {
            "status": "healthy",
            "database": "connected"
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e)
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8001,
    )
