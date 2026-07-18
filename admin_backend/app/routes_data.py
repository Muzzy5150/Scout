import logging
from fastapi import APIRouter, Depends, HTTPException, status, Query
from datetime import datetime, timedelta, timezone
from app.database import db

logger = logging.getLogger(__name__)
from app.auth import get_current_user
from app.models import UserRole
from bson import ObjectId
from typing import Optional
from math import ceil
import json
import os
import re
from pathlib import Path

router = APIRouter(prefix="/data", tags=["Data Isolation"])

def calculate_simple_time_ago(timestamp) -> str:
    """
    Calculate simple time difference from timestamp to now.
    Used for 'Incoming' - when lead entered our system.
    """
    if not timestamp:
        return "Unknown"
    
    # Handle both datetime objects and string timestamps
    if isinstance(timestamp, str):
        try:
            timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        except ValueError:
            return "Unknown"
    
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    diff = now - timestamp
    total_seconds = int(diff.total_seconds())
    
    if total_seconds < 60:
        return "Just now"
    elif total_seconds < 3600:
        minutes = total_seconds // 60
        return f"about {minutes} minute{'s' if minutes != 1 else ''} ago"
    elif total_seconds < 86400:
        hours = total_seconds // 3600
        return f"about {hours} hour{'s' if hours != 1 else ''} ago"
    elif total_seconds < 604800:
        days = total_seconds // 86400
        return f"about {days} day{'s' if days != 1 else ''} ago"
    elif total_seconds < 2592000:
        weeks = total_seconds // 604800
        return f"about {weeks} week{'s' if weeks != 1 else ''} ago"
    else:
        months = total_seconds // 2592000
        return f"about {months} month{'s' if months != 1 else ''} ago"

def parse_craigslist_post_time(post_time_str: str) -> int:
    """
    Parse Craigslist post time string and return minutes.
    Example: "about 5 hours ago" -> 300 minutes
    """
    if not post_time_str:
        return 0
    
    hours = 0
    minutes = 0
    
    # Match hours
    m = re.search(r"(\d+)\s*hour", post_time_str, re.IGNORECASE)
    if m:
        hours = int(m.group(1))
    
    # Match minutes
    m = re.search(r"(\d+)\s*minute", post_time_str, re.IGNORECASE)
    if m:
        minutes = int(m.group(1))
    
    return hours * 60 + minutes

def calculate_time_ago(created_at, original_post_time: str = None) -> str:
    """
    Calculate actual post time by combining:
    1. created_at: when we scraped the listing
    2. original_post_time: Craigslist's "X hours ago" at scrape time
    3. current time
    
    Returns string like '2 hours ago', '3 days ago', etc.
    """
    if not created_at:
        return "Unknown"
    
    # Handle both datetime objects and string timestamps
    if isinstance(created_at, str):
        try:
            created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
        except ValueError:
            return "Unknown"
    
    # Parse the original Craigslist post time (e.g., "5 hours ago")
    minutes_ago_at_scrape = parse_craigslist_post_time(original_post_time) if original_post_time else 0
    
    # Calculate actual post time: created_at + time_ago_at_scrape
    actual_post_time = created_at - timedelta(minutes=minutes_ago_at_scrape)
    
    # Calculate difference from now
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    diff = now - actual_post_time
    
    total_seconds = int(diff.total_seconds())
    
    if total_seconds < 60:
        return "Just now"
    elif total_seconds < 3600:
        minutes = total_seconds // 60
        return f"about {minutes} minute{'s' if minutes != 1 else ''} ago"
    elif total_seconds < 86400:
        hours = total_seconds // 3600
        return f"about {hours} hour{'s' if hours != 1 else ''} ago"
    elif total_seconds < 604800:
        days = total_seconds // 86400
        return f"about {days} day{'s' if days != 1 else ''} ago"
    elif total_seconds < 2592000:
        weeks = total_seconds // 604800
        return f"about {weeks} week{'s' if weeks != 1 else ''} ago"
    else:
        months = total_seconds // 2592000
        return f"about {months} month{'s' if months != 1 else ''} ago"

# Collections
listings_collection = db["listings"]
calls_collection = db["calls"]
appointments_collection = db[os.getenv("MONGO_DB_CARS_APPOINTMENTS", "appointments")]

# Mapping of states/locations to regions
# User regions map to listing State values
# NOTE: Region enum uses full names: "San Francisco", "Los Angeles", "Sacramento"
REGION_ALIASES = {
    "San Francisco": ["San Francisco", "SF", "san francisco", "Bay Area", "bay area"],
    "Los Angeles": ["Los Angeles", "LA", "los angeles"],
    "Sacramento": ["Sacramento", "sacramento"],
}

def normalize_state_to_user_region(state: Optional[str]) -> Optional[str]:
    """
    Compare listing State field with user region.
    Returns the user region that matches this state.
    """
    if not state:
        return None
    
    # Check each user region's aliases
    for user_region, aliases in REGION_ALIASES.items():
        if state in aliases:
            return user_region
    
    return None

def clean_numeric(value: any) -> Optional[int]:
    """Extract digits from string like '$24,000' or '120k'"""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return int(value)
    
    # Remove non-numeric characters except digits
    digits = "".join([c for c in str(value) if c.isdigit()])
    return int(digits) if digits else None

@router.get("/listings")
async def get_listings(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: Optional[str] = None,
    min_price: Optional[int] = Query(None),
    max_price: Optional[int] = Query(None),
    min_mileage: Optional[int] = Query(None),
    max_mileage: Optional[int] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    """
    Get listings filtered by user's region and optional numeric filters.
    Region and search filters are pushed into MongoDB; numeric filters (price/mileage
    are stored as strings) are applied in Python only when requested.
    """
    role = current_user.get("role", "user")
    query = {}

    # Push region filter into MongoDB instead of loading all docs and filtering in Python
    if role != "admin":
        user_region = current_user.get("region")
        if not user_region:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No region assigned to your account"
            )
        matching_states = REGION_ALIASES.get(user_region, [])
        if matching_states:
            query["State"] = {"$in": matching_states}
        else:
            query["State"] = user_region  # fallback for unlisted region

    # Search filter
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"State": {"$regex": search, "$options": "i"}}
        ]

    has_numeric_filters = any(
        v is not None for v in [min_price, max_price, min_mileage, max_mileage]
    )

    if not has_numeric_filters:
        # Fast path: pagination fully pushed into MongoDB — no full collection scan
        total = listings_collection.count_documents(query)
        skip = (page - 1) * limit
        listings = list(
            listings_collection.find(query).sort("post_time", -1).skip(skip).limit(limit)
        )
    else:
        # Numeric filters: price/mileage are stored as strings so we must filter in Python.
        # Region + search are already in the MongoDB query so the result set is already narrow.
        all_listings = list(listings_collection.find(query).sort("post_time", -1))

        numeric_filtered = []
        for listing in all_listings:
            keep = True

            # Price Filter
            if min_price is not None or max_price is not None:
                price_val = clean_numeric(listing.get("price"))
                if price_val is not None:
                    if min_price is not None and price_val < min_price:
                        keep = False
                    if max_price is not None and price_val > max_price:
                        keep = False
                else:
                    keep = False  # exclude listings with no parseable price when filtering

            # Mileage Filter
            if keep and (min_mileage is not None or max_mileage is not None):
                mileage_val = clean_numeric(
                    listing.get("odometer_miles") or
                    listing.get("Mileage") or
                    listing.get("mileage")
                )
                if mileage_val is not None:
                    if min_mileage is not None and mileage_val < min_mileage:
                        keep = False
                    if max_mileage is not None and mileage_val > max_mileage:
                        keep = False
                else:
                    keep = False  # exclude listings with no parseable mileage when filtering

            if keep:
                numeric_filtered.append(listing)

        total = len(numeric_filtered)
        skip = (page - 1) * limit
        listings = numeric_filtered[skip:skip + limit]

    # Serialise and annotate times
    for listing in listings:
        listing["_id"] = str(listing.pop("_id"))
        if "created_at" in listing:
            original_post_time = listing.get("post_time", "")
            listing["incoming_time"] = calculate_simple_time_ago(listing["created_at"])
            listing["post_time"] = calculate_time_ago(listing["created_at"], original_post_time)
        else:
            listing["incoming_time"] = listing.get("post_time", "Unknown")

    return {
        "items": listings,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": ceil(total / limit) if total > 0 else 1
    }


@router.get("/listings/{listing_id}")
async def get_listing(
    listing_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get a specific listing - user can only access if it's in their region
    """
    try:
        listing = listings_collection.find_one({"_id": ObjectId(listing_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid listing ID")
    
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    # Check region access
    role = current_user.get("role", "user")
    if role != "admin":
        user_region = current_user.get("region")
        # Compare listing State with user region
        listing_state = listing.get("State")
        listing_region = normalize_state_to_user_region(listing_state)
        if listing_region != user_region:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to this listing"
            )
    
    listing["_id"] = str(listing.pop("_id"))
    
    # Fetch calls associated with this lead
    calls = list(calls_collection.find({"lead_id": ObjectId(listing_id)}).sort("created_at", -1))
    for call in calls:
        if "_id" in call:
            call["_id"] = str(call.pop("_id"))
        if "lead_id" in call and isinstance(call["lead_id"], ObjectId):
            call["lead_id"] = str(call["lead_id"])
    listing["calls"] = calls

    # Calculate both times if created_at is available
    if "created_at" in listing:
        # Store original for calculation
        original_post_time = listing.get("post_time", "")
        
        # Incoming: When lead entered our system (simple time from created_at)
        listing["incoming_time"] = calculate_simple_time_ago(listing["created_at"])
        
        # Post Time: Actual Craigslist post time (created_at + original offset)
        listing["post_time"] = calculate_time_ago(listing["created_at"], original_post_time)
    else:
        # Fallback for old data without created_at
        listing["incoming_time"] = listing.get("post_time", "Unknown")
    
    return listing


@router.post("/listings/{listing_id}/deploy-call")
async def deploy_call(
    listing_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Deploy an AI call to the seller of a listing.
    Copies the listing into the appointments collection with status='pending_call'
    so the calling agent picks it up automatically.
    """
    try:
        listing_obj_id = ObjectId(listing_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid listing ID")

    listing = listings_collection.find_one({"_id": listing_obj_id})
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    # Check region access for non-admin users
    role = current_user.get("role", "user")
    if role != "admin":
        user_region = current_user.get("region")
        listing_state = listing.get("State")
        listing_region = normalize_state_to_user_region(listing_state)
        if listing_region != user_region:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to this listing"
            )

    # Validate phone number exists
    phone = (listing.get("contact_info") or {}).get("phone", "").strip()
    if not phone:
        raise HTTPException(
            status_code=400,
            detail="This listing has no phone number. Cannot deploy call."
        )

    # Check if there's already a pending or in-progress call for this listing
    existing = appointments_collection.find_one({"_id": listing_obj_id})
    if existing:
        existing_status = existing.get("status", "")
        if existing_status == "pending_call":
            return {"message": "Call already queued for this listing", "status": "already_pending"}
        if existing_status == "called":
            # Allow re-calling a previously called listing
            pass

    # Build the appointment document with the same _id as the listing
    # so calls (which store lead_id = appointment._id) link back to the listing
    appointment = {
        "_id": listing_obj_id,
        "title": listing.get("title"),
        "price": listing.get("price"),
        "make": listing.get("make"),
        "model_name": listing.get("model_name"),
        "model_year": listing.get("model_year"),
        "contact_info": listing.get("contact_info", {}),
        "description": listing.get("description"),
        "image_url": listing.get("image_url"),
        "vin": listing.get("vin"),
        "State": listing.get("State"),
        "source_url": listing.get("source_url"),
        "region": normalize_state_to_user_region(listing.get("State")) or listing.get("State"),
        "status": "pending_call",
        "notification_sent": False,
        "created_at": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
        "deployed_by": current_user.get("email", "unknown"),
    }

    # Upsert so re-deploying an already-existing appointment just resets it
    appointments_collection.replace_one(
        {"_id": listing_obj_id},
        appointment,
        upsert=True
    )

    # Also mark the listing as contacted so the UI reflects it
    listings_collection.update_one(
        {"_id": listing_obj_id},
        {"$set": {"is_contacted": True, "contacted_at": datetime.now(timezone.utc).replace(tzinfo=None).isoformat()}}
    )

    logger.info(f"Call deployed for listing {listing_id} by {current_user.get('email')}")
    return {"message": "Call deployed successfully. The AI agent will call the seller shortly.", "status": "pending_call"}


@router.post("/listings/{listing_id}/favorite")
async def toggle_favorite(
    listing_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Toggle the favorite status of a listing.
    """
    try:
        listing_obj_id = ObjectId(listing_id)
    except:
        raise HTTPException(status_code=400, detail="Invalid listing ID")
    
    listing = listings_collection.find_one({"_id": listing_obj_id})
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    current_favorite = listing.get("is_favorite", False)
    new_favorite = not current_favorite
    
    listings_collection.update_one(
        {"_id": listing_obj_id},
        {"$set": {"is_favorite": new_favorite}}
    )
    
    return {"message": "Favorite status updated", "is_favorite": new_favorite}


@router.get("/calls")
async def get_calls(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    search: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Get calls filtered by user's region
    Only users with assigned regions can access their region's calls
    """
    # Determine user role
    role = current_user.get("role", "user")
    
    # If admin, no filter
    if role == "admin":
        query = {}
    else:
        query = {}  # Will filter in Python after fetching
    
    # Auto-import if collection is empty
    if calls_collection.count_documents({}) == 0:
        json_path = Path(__file__).parent.parent.parent / "car_dealership.calls.json"
        if json_path.exists():
            print(f"[INFO] Calls collection is empty. Importing from {json_path}...")
            try:
                with open(json_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    for call in data:
                        # Handle BSON formats
                        if "_id" in call and isinstance(call["_id"], dict) and "$oid" in call["_id"]:
                            call["_id"] = ObjectId(call["_id"]["$oid"])
                        if "lead_id" in call and isinstance(call["lead_id"], dict) and "$oid" in call["lead_id"]:
                            call["lead_id"] = ObjectId(call["lead_id"]["$oid"])
                        
                        # Use update_one with upsert to avoid duplicates
                        filter_query = {}
                        if "conversation_id" in call:
                            filter_query = {"conversation_id": call["conversation_id"]}
                        elif "_id" in call:
                            filter_query = {"_id": call["_id"]}

                        if filter_query:
                            calls_collection.update_one(filter_query, {"$set": call}, upsert=True)
                        else:
                            calls_collection.insert_one(call)
                    print(f"[INFO] Successfully imported {len(data)} calls.")
            except Exception as e:
                print(f"[ERROR] Failed to auto-import calls: {e}")
    
    # Add search filter if provided (but exclude "undefined" from frontend)
    if search and search.lower() not in ["undefined", "null", ""]:
        query["$or"] = [
            {"call_summary_title": {"$regex": search, "$options": "i"}},
            {"transcript_summary": {"$regex": search, "$options": "i"}}
        ]
    
    # Get all results (we'll filter by region in Python)
    all_calls = list(calls_collection.find(query))
    print(f"[DEBUG] MongoDB query: {query}")
    print(f"Number of calls found before region filtering: {len(all_calls)}")
    
    # Print first call for debugging
    if all_calls:
        print(f"[DEBUG] First call sample: {all_calls[0]}")
    
    # Filter by region if user is not admin
    if role != "admin":
        user_region = current_user.get("region")
        print(f"[DEBUG] User region: {user_region}")
        if not user_region:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No region assigned to your account"
            )
        filtered_calls = []
        for call in all_calls:
            # Check if call has region field, otherwise try State field
            call_region = call.get("region")
            print(f"[DEBUG] Call region: {call_region}")
            if not call_region and call.get("State"):
                call_region = normalize_state_to_user_region(call.get("State"))
                print(f"[DEBUG] Normalized call region from State: {call_region}")
            if call_region == user_region:
                filtered_calls.append(call)
        all_calls = filtered_calls
    
    print(f"Number of calls after region filtering: {len(all_calls)}")
    
    # Sort by created_at in Python (handles both string and datetime)
    try:
        all_calls.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    except Exception as e:
        logger.warning("Could not sort calls by created_at: %s", e)
    
    # Apply pagination after filtering
    total = len(all_calls)
    skip = (page - 1) * limit
    calls = all_calls[skip:skip + limit]
    
    # Convert ObjectId to string
    for call in calls:
        if "_id" in call:
            call["_id"] = str(call.pop("_id"))
        # Also convert lead_id if it's an ObjectId
        if "lead_id" in call and isinstance(call["lead_id"], ObjectId):
            call["lead_id"] = str(call["lead_id"])
    
    return {
        "items": calls,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": ceil(total / limit) if total > 0 else 1
    }


@router.get("/calls/{call_id}")
async def get_call(
    call_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get a specific call - user can only access if it's in their region
    """
    try:
        call = calls_collection.find_one({"_id": ObjectId(call_id)})
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid call ID")
    
    if not call:
        raise HTTPException(status_code=404, detail="Call not found")
    
    # Check region access
    role = current_user.get("role", "user")
    if role != "admin":
        user_region = current_user.get("region")
        if call.get("region") != user_region:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have access to this call"
            )
    
    call["_id"] = str(call.pop("_id"))
    # Also convert lead_id if it's an ObjectId
    if "lead_id" in call and isinstance(call["lead_id"], ObjectId):
        call["lead_id"] = str(call["lead_id"])
    return call


@router.get("/region-stats")
async def get_region_stats(current_user: dict = Depends(get_current_user)):
    """
    Get statistics for user's region
    """
    role = current_user.get("role", "user")
    
    if role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only users can access region stats"
        )
    
    user_region = current_user.get("region")
    if not user_region:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No region assigned to your account"
        )
    
    query = {"region": user_region}
    
    # Get stats
    total_listings = listings_collection.count_documents(query)
    total_calls = calls_collection.count_documents(query)
    contacted_listings = listings_collection.count_documents({**query, "is_contacted": True})
    
    return {
        "region": user_region,
        "total_listings": total_listings,
        "total_calls": total_calls,
        "contacted_listings": contacted_listings
    }

@router.get("/stats")
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    """
    Get dashboard statistics, filtered by user's region.
    """
    role = current_user.get("role", "user")
    user_region = current_user.get("region")
    
    # Base query for stats
    # For admin, no region filter. For users, filter by mapped State or explicit region field.
    query = {}
    
    if role != "admin":
        if not user_region:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No region assigned to your account"
            )
        # For MongoDB performance, we'd ideally have a 'region' field on all listings.
        # But based on routes_data.py, we often map State -> Region.
        # For counting, we'll collect all states that map to this region.
        matching_states = []
        for reg, aliases in REGION_ALIASES.items():
            if reg == user_region:
                matching_states.extend(aliases)
        
        if matching_states:
             # Use the list of states that map to this user's region
             query["State"] = {"$in": matching_states}
        else:
             # Fallback to explicit region field if any
             query["region"] = user_region

    # 1. Total Leads
    total_leads = listings_collection.count_documents(query)
    
    # 2. Leads Today
    today_str = datetime.now().strftime("%Y-%m-%d")
    yesterday_str = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

    leads_today_query = {**query, "post_time": {"$regex": f"^{today_str}"}}
    leads_today = listings_collection.count_documents(leads_today_query)

    leads_yesterday_query = {**query, "post_time": {"$regex": f"^{yesterday_str}"}}
    leads_yesterday = listings_collection.count_documents(leads_yesterday_query)

    # 3. Contacts Made (is_contacted: True)
    contacts_made_query = {**query, "is_contacted": True}
    contacts_made = listings_collection.count_documents(contacts_made_query)

    # Contacts made yesterday and today
    contacts_yesterday_query = {**query, "is_contacted": True, "contacted_at": {"$regex": f"^{yesterday_str}"}}
    contacts_yesterday = listings_collection.count_documents(contacts_yesterday_query)
    contacts_today_query = {**query, "is_contacted": True, "contacted_at": {"$regex": f"^{today_str}"}}
    contacts_today = listings_collection.count_documents(contacts_today_query)

    # 4. Deals in Progress
    deals_query = {**query, "status": "in_progress"}
    deals_in_progress = listings_collection.count_documents(deals_query)

    deals_yesterday_query = {**query, "status": "in_progress", "updated_at": {"$regex": f"^{yesterday_str}"}}
    deals_yesterday = listings_collection.count_documents(deals_yesterday_query)
    deals_today_query = {**query, "status": "in_progress", "updated_at": {"$regex": f"^{today_str}"}}
    deals_today_count = listings_collection.count_documents(deals_today_query)

    # 5. Conversion Rate
    conversion_rate = (contacts_made / total_leads * 100) if total_leads > 0 else 0

    # Yesterday's conversion rate for growth comparison
    total_leads_yesterday = leads_yesterday
    contacts_yesterday_total_query = {**query, "is_contacted": True, "contacted_at": {"$regex": f"^{yesterday_str}"}}
    contacts_yesterday_total = listings_collection.count_documents(contacts_yesterday_total_query)
    conversion_rate_yesterday = (contacts_yesterday_total / total_leads_yesterday * 100) if total_leads_yesterday > 0 else 0

    def _growth_str(current: float, previous: float) -> str:
        """Return a '+X%' / '-X%' / '0%' growth string."""
        if previous == 0:
            return "+100%" if current > 0 else "0%"
        pct = ((current - previous) / previous) * 100
        sign = "+" if pct >= 0 else ""
        return f"{sign}{pct:.0f}%"

    leads_today_growth = _growth_str(leads_today, leads_yesterday)
    contacts_growth = _growth_str(contacts_today, contacts_yesterday)
    deals_growth = _growth_str(deals_today_count, deals_yesterday)
    conversion_growth = _growth_str(conversion_rate, conversion_rate_yesterday)

    # 6. Favorite Leads (Leads marked as is_favorite: True)
    favorite_leads_data = list(listings_collection.find({**query, "is_favorite": True}).sort("post_time", -1))
    favorite_leads = []
    for fl in favorite_leads_data:
        favorite_leads.append({
            "id": str(fl["_id"]),
            "name": fl.get("title", "Unknown")
        })

    # 6. High Priority Leads (Top 4 most recent)
    high_priority_listing_data = list(listings_collection.find(query).sort("post_time", -1).limit(4))
    high_priority_leads = []
    for lp in high_priority_listing_data:
        high_priority_leads.append({
            "name": lp.get("title", "Unknown"),
            "score": "90%" # Placeholder for probability
        })
    
    # 7. Recent Calls (Top 3 most recent)
    call_query = {}
    if role != "admin":
        call_query["region"] = user_region
        
    recent_calls_data = list(calls_collection.find(call_query).sort("created_at", -1).limit(3))
    
    recent_calls = []
    for c in recent_calls_data:
        recent_calls.append({
            "id": str(c["_id"]),
            "title": c.get("call_summary_title") or (c.get("status") == "missed" and "Missed Call") or "Voice Negotiation",
            "time": calculate_simple_time_ago(c.get("created_at")),
            "status": c.get("status") or "completed"
        })

    return {
        "leads_today": leads_today,
        "contacts_made": contacts_made,
        "total_leads": total_leads,
        "leads_today_growth": leads_today_growth,
        "contacts_growth": contacts_growth,
        "deals_growth": deals_growth,
        "conversion_growth": conversion_growth,
        "favorite_leads": favorite_leads,
        "high_priority_leads": high_priority_leads,
        "recent_calls": recent_calls
    }
