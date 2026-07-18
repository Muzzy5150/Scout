import logging
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from typing import List, Dict, Optional
from pydantic import BaseModel

logger = logging.getLogger(__name__)
from app.auth import get_current_user, check_admin_permission
from app.models import UserRole
from app.database import car_parts_catalog_collection
import json
import os
from pathlib import Path
from datetime import datetime, timedelta
import sys

# Add lib directory to path
lib_path = Path(__file__).parent.parent.parent / "lib"
sys.path.insert(0, str(lib_path))

try:
    from SimpleCarPartScraper import scrape_and_cache
except ImportError:
    scrape_and_cache = None

try:
    from CarPartSearchAutomation import CarPartSearchAutomation
except ImportError:
    CarPartSearchAutomation = None

try:
    from CarPartDataScraper import CarPartDataScraper
except ImportError:
    CarPartDataScraper = None

router = APIRouter(prefix="/parts", tags=["Auto Parts"])

# Cache file path
CACHE_FILE = Path(__file__).parent.parent.parent / "car_parts_data.json"
CACHE_DURATION_HOURS = 24  # Refresh cache every 24 hours

# Fallback data in case scraping fails
FALLBACK_DATA = {
    "years": list(range(2025, 1949, -1)),
    "makes": [
        "Acura", "Alfa Romeo", "Aston Martin", "Audi", "BMW", "Buick", "Cadillac", 
        "Chevrolet", "Chrysler", "Dodge", "Ferrari", "Fiat", "Ford", "GMC", "Genesis", 
        "Honda", "Hyundai", "Infiniti", "Jaguar", "Jeep", "Kia", "Land Rover", "Lexus", 
        "Lincoln", "Maserati", "Mazda", "Mercedes-Benz", "Mini", "Mitsubishi", "Nissan", 
        "Porsche", "Ram", "Subaru", "Tesla", "Toyota", "Volkswagen", "Volvo"
    ],
    "categories": [
        "Air & Fuel", "Axle & Brakes", "Body", "Electrical", "Engine", "Glass",
        "Heating & Cooling", "Interior", "Lamps", "Steering & Suspension", "Transmission"
    ],
    "all_subcategories": {}
}


def load_cached_data() -> Dict:
    """Load data from cache file or fallback"""
    print(f"Loading cache from: {CACHE_FILE}")
    print(f"Cache file exists: {CACHE_FILE.exists()}")
    
    try:
        if CACHE_FILE.exists():
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            print(f"Cache loaded successfully")
            print(f"Data keys: {data.keys()}")
            print(f"Number of makes: {len(data.get('makes', []))}")
            print(f"Number of models_by_make entries: {len(data.get('models_by_make', {}))}")
            print(f"Number of subcategories: {len(data.get('all_subcategories', {}))}")
                
            # Check if cache is still valid
            scraped_at = datetime.strptime(data.get("scraped_at", "2000-01-01 00:00:00"), "%Y-%m-%d %H:%M:%S")
            if datetime.now() - scraped_at < timedelta(hours=CACHE_DURATION_HOURS):
                print("Cache is valid, using cached data")
                return data
            else:
                print(f"Cache expired (older than {CACHE_DURATION_HOURS} hours)")
                
    except Exception as e:
        print(f"Error loading cache: {e}")
        import traceback
        traceback.print_exc()
    
    print("Using FALLBACK_DATA")
    return FALLBACK_DATA


def refresh_cache_in_background():
    """Refresh cache by scraping Car-Part.com"""
    try:
        if scrape_and_cache:
            print("Starting background scrape...")
            scrape_and_cache()
            print("Background scrape completed")
    except Exception as e:
        print(f"Background scrape failed: {e}")


# Load initial data
CACHED_DATA = load_cached_data()

@router.get("/years")
async def get_years(current_user: dict = Depends(get_current_user)):
    """Get available years (from database or scraped data)"""
    try:
        # Get all years from database
        years_cursor = car_parts_catalog_collection.find({}, {"year": 1, "_id": 0}).sort("year", -1)
        db_years = [doc["year"] for doc in years_cursor]
        
        if db_years:
            return {"years": db_years, "source": "database"}
    except Exception as e:
        print(f"Error fetching years from database: {e}")
    
    # Fallback to cached data
    return {"years": CACHED_DATA.get("years", FALLBACK_DATA["years"]), "source": "cache"}

@router.get("/makes")
async def get_makes(year: Optional[int] = None, current_user: dict = Depends(get_current_user)):
    """Get car makes for a specific year (from database)"""
    try:
        if year:
            # Get makes for specific year
            year_data = car_parts_catalog_collection.find_one({"year": year})
            if year_data and "makes" in year_data:
                return {"makes": year_data["makes"], "year": year, "source": "database"}
    except Exception as e:
        print(f"Error fetching makes from database: {e}")
    
    # Fallback to cached data
    return {"makes": CACHED_DATA.get("makes", FALLBACK_DATA["makes"]), "source": "cache"}

@router.get("/models/{make}")
async def get_models(make: str, year: Optional[int] = None, current_user: dict = Depends(get_current_user)):
    """Get models for a specific make and year"""
    try:
        if year:
            # Get models for specific year and make
            year_data = car_parts_catalog_collection.find_one({"year": year})
            if year_data and "models_by_make" in year_data:
                models_by_make = year_data["models_by_make"]
                
                # Normalize make name
                make_key = None
                for key in models_by_make.keys():
                    if key.lower() == make.lower():
                        make_key = key
                        break
                
                if make_key and models_by_make.get(make_key):
                    return {"models": models_by_make[make_key], "year": year, "make": make_key, "source": "database"}
    except Exception as e:
        print(f"Error fetching models from database: {e}")
    
    # Fallback to cached data
    models_by_make = CACHED_DATA.get("models_by_make", {})
    
    # Normalize make name
    make_key = None
    for key in models_by_make.keys():
        if key.lower() == make.lower():
            make_key = key
            break
    
    if make_key and models_by_make.get(make_key):
        return {"models": models_by_make[make_key], "source": "cache"}
    
    # If make not in cache, return empty list
    return {"models": [], "source": "not_found"}

@router.get("/categories")
async def get_categories(current_user: dict = Depends(get_current_user)):
    """Get all part categories (from scraped data)"""
    return {"categories": CACHED_DATA.get("categories", FALLBACK_DATA["categories"])}

@router.get("/subcategories/{category}")
async def get_subcategories(category: str, current_user: dict = Depends(get_current_user)):
    """Get subcategories for a specific category (from scraped data)"""
    all_subcategories = CACHED_DATA.get("all_subcategories", {})
    
    # Normalize category name
    category_key = None
    for key in all_subcategories.keys():
        if key.lower() == category.lower():
            category_key = key
            break
    
    if category_key and all_subcategories.get(category_key):
        return {"subcategories": all_subcategories[category_key]}
    
    raise HTTPException(status_code=404, detail="Category not found or not yet scraped")

class PartsSearchRequest(BaseModel):
    year: Optional[int] = None
    make: Optional[str] = None
    model: Optional[str] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    postal_code: Optional[str] = None

@router.post("/search")
async def search_parts(
    request: PartsSearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Search for auto parts with filters
    This endpoint will be connected to your parts inventory system
    """
    search_criteria = {
        "year": request.year,
        "make": request.make,
        "model": request.model,
        "category": request.category,
        "subcategory": request.subcategory,
        "postal_code": request.postal_code,
        "user_region": current_user.get("region")
    }
    
    print("\n" + "="*60)
    print("PARTS SEARCH REQUEST RECEIVED:")
    print("="*60)
    print(f"Year: {request.year}")
    print(f"Make: {request.make}")
    print(f"Model: {request.model}")
    print(f"Category: {request.category}")
    print(f"Subcategory: {request.subcategory}")
    print(f"Postal Code: {request.postal_code}")
    print(f"User Region: {current_user.get('region')}")
    print(f"User: {current_user.get('username')}")
    print("="*60 + "\n")
    
    # Perform automated search on Car-Part.com
    if CarPartSearchAutomation and all([request.year, request.make, request.model, request.category, request.subcategory]):
        try:
            print("🤖 Starting automated Car-Part.com search...")
            automation = CarPartSearchAutomation(headless=True)  # Set to False to see browser
            
            search_results = automation.search_parts(
                year=request.year,
                make=request.make,
                model=request.model,
                category=request.category,
                subcategory=request.subcategory,
                postal_code=request.postal_code
            )
            
            automation.close()
            
            if search_results.get("success"):
                print(f"✅ Found {search_results.get('count', 0)} parts on Car-Part.com")
                return {
                    "message": f"Found {search_results.get('count', 0)} parts from Car-Part.com",
                    "search_criteria": search_criteria,
                    "results": search_results.get("results", []),
                    "source": "car-part.com"
                }
            else:
                print(f"⚠️ Search failed: {search_results.get('error')}")
                return {
                    "message": "Car-Part.com search encountered an error",
                    "search_criteria": search_criteria,
                    "error": search_results.get("error"),
                    "results": []
                }
                
        except Exception as e:
            print(f"❌ Automation error: {e}")
            return {
                "message": "Automation error - returning search criteria only",
                "search_criteria": search_criteria,
                "error": str(e),
                "results": []
            }
    else:
        # Fallback if automation not available or missing required fields
        return {
            "message": "Parts search feature - automation not available or missing required fields",
            "search_criteria": search_criteria,
            "results": []
        }

@router.get("/form-data")
async def get_all_form_data(year: Optional[int] = None, current_user: dict = Depends(get_current_user)):
    """Get all form dropdown data in one call (from database or scraped data)"""
    try:
        if year:
            # Get data for specific year from database
            year_data = car_parts_catalog_collection.find_one({"year": year})
            if year_data:
                return {
                    "year": year,
                    "makes": year_data.get("makes", []),
                    "categories": year_data.get("categories", FALLBACK_DATA["categories"]),
                    "models_by_make": year_data.get("models_by_make", {}),
                    "subcategories_by_category": year_data.get("subcategories_by_category", {}),
                    "scraped_at": year_data.get("scraped_at", "N/A"),
                    "source": "database"
                }
        
        # Get all years from database
        years_cursor = car_parts_catalog_collection.find({}, {"year": 1, "_id": 0}).sort("year", -1)
        db_years = [doc["year"] for doc in years_cursor]
        
        if db_years:
            return {
                "years": db_years,
                "makes": [],  # User must select year first
                "categories": FALLBACK_DATA["categories"],
                "models_by_make": {},
                "subcategories_by_category": {},
                "message": "Please select a year to load makes and models",
                "source": "database"
            }
    except Exception as e:
        print(f"Error fetching form data from database: {e}")
    
    # Fallback to cached data
    return {
        "years": CACHED_DATA.get("years", FALLBACK_DATA["years"]),
        "makes": CACHED_DATA.get("makes", FALLBACK_DATA["makes"]),
        "categories": CACHED_DATA.get("categories", FALLBACK_DATA["categories"]),
        "models_by_make": CACHED_DATA.get("models_by_make", {}),
        "all_subcategories": CACHED_DATA.get("all_subcategories", {}),
        "scraped_at": CACHED_DATA.get("scraped_at", "N/A"),
        "cache_status": "cached" if CACHE_FILE.exists() else "fallback",
        "source": "cache"
    }

@router.post("/refresh-cache")
async def refresh_cache(
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(check_admin_permission(UserRole.ADMIN))
):
    """
    Manually trigger cache refresh (Admin only)
    Scrapes latest data from Car-Part.com
    """
    
    if not scrape_and_cache:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Scraper not available. Install selenium: pip install selenium"
        )
    
    # Trigger scraping in background
    background_tasks.add_task(refresh_cache_in_background)
    
    return {
        "message": "Cache refresh started in background",
        "note": "This may take several minutes. Data will be updated automatically."
    }

def scrape_all_years_background():
    """Background task to scrape all years and save to database"""
    try:
        from app.config import get_settings
        settings = get_settings()
        
        print("🚀 Starting comprehensive year-by-year scraping...")
        scraper = CarPartDataScraper(
            mongodb_url=settings.MONGODB_URL,
            database_name=settings.DATABASE_NAME,
            headless=True
        )
        scraper.scrape_all_years()
        print("✅ Comprehensive scraping completed!")
    except Exception as e:
        print(f"❌ Scraping error: {e}")
        import traceback
        traceback.print_exc()

@router.post("/scrape-all-years")
async def scrape_all_years(
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(check_admin_permission(UserRole.ADMIN))
):
    """
    Scrape all years from Car-Part.com and save to database (Admin only)
    WARNING: This can take 1-2 hours depending on number of years!
    """
    
    if not CarPartDataScraper:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Scraper not available. Check CarPartDataScraper.py"
        )
    
    # Trigger scraping in background
    background_tasks.add_task(scrape_all_years_background)
    
    return {
        "message": "Comprehensive year-by-year scraping started in background",
        "warning": "This process can take 1-2 hours. Check server logs for progress.",
        "note": "Data will be saved to database as each year is scraped."
    }

@router.get("/cache-status")
async def get_cache_status(current_user: dict = Depends(check_admin_permission(UserRole.ADMIN))):
    """Check cache status, database status, and data age (Admin only)"""
    status_info = {
        "database": {},
        "cache_file": {}
    }
    
    # Check database
    try:
        total_years = car_parts_catalog_collection.count_documents({})
        
        if total_years > 0:
            # Get latest year data
            latest = car_parts_catalog_collection.find_one(sort=[("year", -1)])
            oldest = car_parts_catalog_collection.find_one(sort=[("year", 1)])
            
            # Get most recent scrape time
            most_recent_scrape = car_parts_catalog_collection.find_one(
                sort=[("scraped_at", -1)]
            )
            
            status_info["database"] = {
                "exists": True,
                "years_count": total_years,
                "latest_year": latest.get("year") if latest else None,
                "oldest_year": oldest.get("year") if oldest else None,
                "last_scraped": most_recent_scrape.get("scraped_at") if most_recent_scrape else "Unknown",
                "sample_makes_count": len(latest.get("makes", [])) if latest else 0,
                "sample_models_count": sum(len(v) for v in latest.get("models_by_make", {}).values()) if latest else 0
            }
        else:
            status_info["database"] = {
                "exists": False,
                "message": "No data in database. Run /scrape-all-years to populate."
            }
    except Exception as e:
        status_info["database"] = {
            "error": str(e),
            "message": "Could not connect to database"
        }
    
    # Check cache file
    if CACHE_FILE.exists():
        scraped_at = CACHED_DATA.get("scraped_at", "Unknown")
        age_hours = 0
        try:
            scraped_time = datetime.strptime(scraped_at, "%Y-%m-%d %H:%M:%S")
            age_hours = (datetime.now() - scraped_time).total_seconds() / 3600
        except ValueError as e:
            logger.warning("Could not parse cache scraped_at timestamp '%s': %s", scraped_at, e)
        
        status_info["cache_file"] = {
            "exists": True,
            "scraped_at": scraped_at,
            "age_hours": round(age_hours, 2),
            "expires_in_hours": max(0, CACHE_DURATION_HOURS - age_hours),
            "data_counts": {
                "years": len(CACHED_DATA.get("years", [])),
                "makes": len(CACHED_DATA.get("makes", [])),
                "categories": len(CACHED_DATA.get("categories", [])),
                "subcategories": sum(len(v) for v in CACHED_DATA.get("all_subcategories", {}).values())
            }
        }
    else:
        status_info["cache_file"] = {
            "exists": False,
            "status": "Using fallback data",
            "message": "Run /refresh-cache to scrape live data"
        }
    
    return status_info
