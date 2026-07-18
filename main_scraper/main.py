import certifi
from fastapi import FastAPI
from fastapi.responses import StreamingResponse  # ========== SSE STREAMING IMPORT ==========
import threading
import time
import os
import dotenv
import logging
import asyncio  # ========== SSE STREAMING IMPORT ==========

dotenv.load_dotenv()

from lib.Scraper import scrape_craigslist
from lib.ListingDetailScraper import create_driver, close_driver, scrape_listing
from lib.filter_automation import apply_filters_and_get_top_listing_urls
from lib.LLMEnrich import GetLlmResponse, GetLlmResponseWithJudge
from lib.utils import parse_post_time

import json
from openai import OpenAI
from pymongo import MongoClient
from datetime import datetime, timezone

# OpenAI client for embeddings
_openai_client = OpenAI()


def generate_embedding(listing: dict) -> list:
    """Generate an embedding vector for a listing using OpenAI.
    Combines key fields into a single text string and returns the embedding.
    Returns an empty list on failure so the listing can still be saved."""
    try:
        title = listing.get('title', '')
        description = listing.get('description', '')
        price = listing.get('price', '')
        mileage = listing.get('odometer_miles', '')
        make = listing.get('make', '')
        model_name = listing.get('model_name', '')
        year = listing.get('model_year', '')
        state = listing.get('State', '')
        text = f"{title} {make} {model_name} {year} {description} {price} {mileage} miles {state}"
        # Truncate to avoid token limits (8191 tokens max for text-embedding-3-small)
        text = text[:8000]
        response = _openai_client.embeddings.create(
            model="text-embedding-3-small",
            input=text,
            dimensions=1024
        )
        return response.data[0].embedding
    except Exception as e:
        logging.error(f"[EMBEDDING] Failed to generate embedding: {e}")
        return []

# Configure logging
logging.basicConfig(
    level=logging.INFO,  # Change to DEBUG if you want more details
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# MongoDB setup (edit URI and db/collection via environment variables)
MONGO_URI = os.getenv('MONGO_URI', "mongodb://localhost:27017/")
MONGO_DB = os.getenv('MONGO_DB', "car_dealership")
MONGO_COLLECTION = os.getenv('MONGO_COLLECTION', "listings")
mongo_client = MongoClient(MONGO_URI, tlsCAFile=certifi.where())
mongo_collection = mongo_client[MONGO_DB][MONGO_COLLECTION]
# Collection for filtered searches
MONGO_FILTERED_COLLECTION = os.getenv('MONGO_FILTERED_COLLECTION', 'filtered_listings')
filtered_collection = mongo_client[MONGO_DB][MONGO_FILTERED_COLLECTION]

_dev_mode = os.getenv("ENVIRONMENT", "development").lower() != "production"
app = FastAPI(
    docs_url="/docs" if _dev_mode else None,
    redoc_url="/redoc" if _dev_mode else None,
)

# Craigslist URL to scrape (example: cars+trucks in North Jersey,LA and SF)
urlLA = 'https://losangeles.craigslist.org/search/los-angeles-ca/cta?auto_title_status=1&auto_title_status=6&bundleDuplicates=1&condition=10&condition=20&condition=30&condition=40&condition=50&language=5&lat=34.0513&lon=-118.2171&postedToday=1&purveyor=owner&search_distance=14#search=2~gallery~0'
urlSac = 'https://sacramento.craigslist.org/search/sacramento-ca/cta?auto_title_status=1&auto_title_status=6&bundleDuplicates=1&condition=10&condition=20&condition=30&condition=40&condition=50&language=5&lat=38.584&lon=-121.466&postedToday=1&purveyor=owner&search_distance=21'
urlSF = 'https://sfbay.craigslist.org/search/san-francisco-ca/cta?auto_title_status=1&auto_title_status=6&bundleDuplicates=1&condition=10&condition=20&condition=30&condition=40&condition=50&language=5&lat=37.742&lon=-122.436&postedToday=1&purveyor=owner&search_distance=8.3#search=2~gallery~0'

# Base URLs specifically for the filter automation (do NOT modify the original
# `urlLA` / `urlSac` / `urlSF` values above; those are kept for their original
# purposes). These are plain region search base URLs without pre-applied filters
# so the filter automation can apply UI filters correctly.
filter_base_LA = 'https://losangeles.craigslist.org/search/los-angeles-ca/cta'
filter_base_Sac = 'https://sacramento.craigslist.org/search/sacramento-ca/cta'
filter_base_SF = 'https://sfbay.craigslist.org/search/san-francisco-ca/cta'

CRAIGSLIST_CATEGORY_CODES = {
    'cars-trucks': 'cta',
    'computers': 'sya',
    'electronics': 'ela',
    'furniture': 'fua',
    'tools': 'tla',
    'collectibles': 'cla',
    'general': 'sss',
}

CRAIGSLIST_REGIONS = {
    'Los Angeles': 'https://losangeles.craigslist.org/search/los-angeles-ca/{code}',
    'San Francisco': 'https://sfbay.craigslist.org/search/san-francisco-ca/{code}',
    'Sacramento': 'https://sacramento.craigslist.org/search/sacramento-ca/{code}',
}


def marketplace_regions(filter_json):
    """Return category-aware Craigslist search URLs for configured regions."""
    category = str((filter_json or {}).get('category') or 'general').lower()
    code = CRAIGSLIST_CATEGORY_CODES.get(category, CRAIGSLIST_CATEGORY_CODES['general'])
    return [(name, template.format(code=code)) for name, template in CRAIGSLIST_REGIONS.items()]


def attach_listing_metadata(details, filter_json, base, region_name=None):
    """Normalize legacy scraper output into the shared marketplace listing shape."""
    category = str((filter_json or {}).get('category') or 'general').lower()
    details['_filtered_by'] = filter_json
    details['_region_base'] = base
    details['_region_name'] = region_name or details.get('_region_name', '')
    details['source'] = 'craigslist'
    details['category'] = category
    details.setdefault('attributes', {})
    details.setdefault('source_url', details.get('url'))
    return details


@app.get('/sources')
def marketplace_sources():
    """Describe connector availability without bypassing marketplace controls."""
    return {
        'sources': [
            {'id': 'craigslist', 'status': 'enabled', 'mode': 'public-listing-search'},
            {
                'id': 'facebook',
                'status': 'connector_required',
                'mode': 'user-authorized-import',
                'message': 'Configure a Meta-approved or user-authorized connector; automated login scraping is intentionally disabled.',
            },
        ]
    }



def _run_scrape_for_url(time_threshold_minutes: int, url: str):
    """Run the full scrape+enrich flow for a single URL. Returns list of inserted docs."""
    listings = scrape_craigslist(url)
    enriched_results = []
    driver = create_driver()
    try:
        for listing in listings:
            details = scrape_listing(driver, listing['link'])
            if not details:
                continue
            if 'State' in listing:
                details['State'] = listing['State']
            elif 'city' in listing:
                details['State'] = listing['city']
            post_time_str = details.get('post_time', '')
            minutes_ago = parse_post_time(post_time_str)
            if minutes_ago > time_threshold_minutes:
                break
            enriched = GetLlmResponseWithJudge(details)
            try:
                enriched_dict = json.loads(enriched)
                # Ensure the original listing URL is preserved in the saved document
                # prefer details['url'] (returned by scrape_listing), fallback to listing['link']
                if 'source_url' not in enriched_dict:
                    enriched_dict['source_url'] = details.get('url') or listing.get('link')
                if 'odometer_miles' not in enriched_dict or enriched_dict.get('odometer_miles') in (None, '', 0):
                    # keep numeric if available else None
                    enriched_dict['odometer_miles'] = details.get('odometer_miles')
                    print(f"[INFO] added odometer_miles: {enriched_dict['odometer_miles']}")
            except Exception:
                enriched_results.append({'error': 'LLM output not valid JSON', 'raw': enriched})
                continue
            contact_info = enriched_dict.get('contact_info', {})
            has_contact = False
            if isinstance(contact_info, dict):
                phone = contact_info.get('phone', '')
                email = contact_info.get('email', '')
                # Handle if phone/email are lists or strings
                if isinstance(phone, list):
                    phone = phone[0] if phone else ''
                if isinstance(email, list):
                    email = email[0] if email else ''
                phone = str(phone).strip()
                email = str(email).strip()
                if phone or email:
                    has_contact = True
            if not has_contact:
                continue
            enriched_dict['is_contacted'] = False
            vin = enriched_dict.get('vin', '')
            # Only use VIN for deduplication if it looks valid (17 alphanumeric chars, no I/O/Q)
            if isinstance(vin, str):
                vin = vin.strip().upper()
                if not (len(vin) == 17 and all(c.isalnum() and c not in 'IOQ' for c in vin)):
                    vin = ''
            else:
                vin = ''
            query = None
            if vin:
                query = {'vin': vin}
            else:
                query = {
                    'title': enriched_dict.get('title', '').strip(),
                    'price': enriched_dict.get('price', '').strip(),
                    'image_url': enriched_dict.get('image_url', '').strip(),
                    'contact_info.phone': contact_info.get('phone', '').strip(),
                    'contact_info.email': contact_info.get('email', '').strip(),
                    # include source_url in dedupe query when vin not present
                    'source_url': enriched_dict.get('source_url', '').strip()
                }
            existing = mongo_collection.find_one(query)
            if existing is None:
                # Add timestamp for when the lead was created in our system
                enriched_dict['created_at'] = datetime.now(timezone.utc).replace(tzinfo=None)
                # Generate and attach embedding vector for vector search
                enriched_dict['embedding'] = generate_embedding(enriched_dict)
                mongo_collection.insert_one(enriched_dict)
                enriched_results.append(enriched_dict)
            else:
                pass
        return enriched_results
    finally:
        close_driver(driver)


@app.post('/filter_search_and_scrape/')
def filter_search_and_scrape(filter_json: dict, max_results: int = 3):
    """Apply UI filters from `filter_json` on Craigslist (via Selenium), run the flow for
    the three configured regions (urlLA, urlSF, urlSac), scrape up to `max_results` listings per region,
    and return the collected listing details without saving to the database.
    """
    print(f"[INFO] Starting filter search with filters: {filter_json}")
    driver = create_driver()
    results = []
    try:
        # Use the dedicated filter base URLs for the filter automation feature
        regions = marketplace_regions(filter_json)
        for region_name, base in regions:
            try:
                urls = apply_filters_and_get_top_listing_urls(driver, base, filter_json, max_results=max_results)
            except Exception as e:
                print(f"[WARN] filter run failed for {base}: {e}")
                urls = []
            for u in urls:
                if len(results) >= max_results:
                    break
                print(f"[INFO] Scraping listing URL: {u}")
                try:
                    details = scrape_listing(driver, u)
                except Exception as e:
                    print(f"[WARN] scrape_listing failed for {u}: {e}")
                    details = None
                if not details:
                    continue
                # attach filter metadata and region
                attach_listing_metadata(details, filter_json, base, region_name)
                #check if contact info present
                contact_info = details.get('contact_info', {})
                has_contact = False
                if isinstance(contact_info, dict):
                    phone = contact_info.get('phone', '')
                    email = contact_info.get('email', '')
                    # Handle if phone/email are lists or strings
                    if isinstance(phone, list):
                        phone = phone[0] if phone else ''
                    if isinstance(email, list):
                        email = email[0] if email else ''
                    phone = str(phone).strip()
                    email = str(email).strip()
                    if phone or email:
                        has_contact = True
                if not has_contact:
                    print(f"[INFO] Skipping listing without contact info: {u}")
                    continue
                results.append(details)
        print(f"[INFO] Filter search and scrape completed, total results: {len(results)}")
        print(f"Results : {results}")
        return {"count": len(results), "results": results}
    finally:
        close_driver(driver)


# ========================= START: SSE STREAMING ENDPOINT =========================
@app.post('/filter_search_and_scrape_stream/')
async def filter_search_and_scrape_stream(filter_json: dict, max_results: int = 3):
    """
    SSE STREAMING VERSION: Apply UI filters and stream results as they are scraped.
    Each listing is sent immediately via Server-Sent Events (SSE) instead of waiting for all results.
    """
    print(f"[SSE-STREAM] ===== Starting SSE streaming search =====")
    print(f"[SSE-STREAM] Filters: {filter_json}")
    print(f"[SSE-STREAM] Max results: {max_results}")
    
    async def event_generator():
        driver = create_driver()
        print(f"[SSE-STREAM] WebDriver created successfully")
        
        try:
            # Send initial status event
            init_event = {'type': 'status', 'message': 'Starting search...', 'region': 'init'}
            print(f"[SSE-STREAM] Sending event: {init_event}")
            yield f"data: {json.dumps(init_event)}\n\n"
            
            regions = marketplace_regions(filter_json)
            total_count = 0
            
            for region_name, base in regions:
                print(f"[SSE-STREAM] ===== Processing region: {region_name} =====")
                
                # Send region status event
                region_event = {'type': 'status', 'message': f'Searching {region_name}...', 'region': region_name}
                print(f"[SSE-STREAM] Sending event: {region_event}")
                yield f"data: {json.dumps(region_event)}\n\n"
                
                try:
                    print(f"[SSE-STREAM] Applying filters for {region_name}...")
                    urls = apply_filters_and_get_top_listing_urls(driver, base, filter_json, max_results=max_results)
                    print(f"[SSE-STREAM] Found {len(urls)} URLs in {region_name}")
                except Exception as e:
                    error_msg = f"Failed to search {region_name}: {str(e)}"
                    print(f"[SSE-STREAM] ERROR: {error_msg}")
                    error_event = {'type': 'error', 'message': error_msg, 'region': region_name}
                    yield f"data: {json.dumps(error_event)}\n\n"
                    continue
                
                for idx, u in enumerate(urls, 1):
                    if total_count >= max_results:
                        print(f"[SSE-STREAM] Reached max_results limit ({max_results}), stopping")
                        break
                    
                    print(f"[SSE-STREAM] Scraping listing {idx}/{len(urls)} from {region_name}: {u}")
                    
                    try:
                        details = scrape_listing(driver, u)
                        if not details:
                            print(f"[SSE-STREAM] No details returned for {u}, skipping")
                            continue
                        
                        print(f"[SSE-STREAM] Successfully scraped: {details.get('title', 'Unknown')}")
                        
                        # Add metadata
                        attach_listing_metadata(details, filter_json, base, region_name)
                        
                        # Check contact info
                        contact_info = details.get('contact_info', {})
                        has_contact = False
                        if isinstance(contact_info, dict):
                            phone = contact_info.get('phone', '')
                            email = contact_info.get('email', '')
                            if isinstance(phone, list):
                                phone = phone[0] if phone else ''
                            if isinstance(email, list):
                                email = email[0] if email else ''
                            phone = str(phone).strip()
                            email = str(email).strip()
                            if phone or email:
                                has_contact = True
                        
                        if not has_contact:
                            print(f"[SSE-STREAM] No contact info found, skipping listing")
                            continue
                        
                        # Stream this listing immediately
                        total_count += 1
                        listing_event = {
                            'type': 'listing', 
                            'data': details, 
                            'count': total_count,
                            'region': region_name
                        }
                        print(f"[SSE-STREAM] *** STREAMING LISTING #{total_count} *** : {details.get('title', 'Unknown')}")
                        yield f"data: {json.dumps(listing_event)}\n\n"
                        
                    except Exception as e:
                        error_msg = f"Failed to scrape listing: {str(e)}"
                        print(f"[SSE-STREAM] ERROR scraping {u}: {error_msg}")
                        error_event = {'type': 'error', 'message': error_msg, 'url': u}
                        yield f"data: {json.dumps(error_event)}\n\n"
            
            # Send completion event
            complete_event = {'type': 'complete', 'total': total_count}
            print(f"[SSE-STREAM] ===== SEARCH COMPLETE ===== Total listings: {total_count}")
            print(f"[SSE-STREAM] Sending event: {complete_event}")
            yield f"data: {json.dumps(complete_event)}\n\n"
            
        except Exception as e:
            error_msg = f"Fatal error in stream: {str(e)}"
            print(f"[SSE-STREAM] FATAL ERROR: {error_msg}")
            error_event = {'type': 'error', 'message': error_msg}
            yield f"data: {json.dumps(error_event)}\n\n"
        finally:
            print(f"[SSE-STREAM] Closing WebDriver")
            close_driver(driver)
            print(f"[SSE-STREAM] ===== Stream ended =====")
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")
# ========================= END: SSE STREAMING ENDPOINT =========================


@app.get("/scrape_and_enrich/")
def scrape_and_enrich(time_threshold_minutes: int = None, url: str = None):
    # read default interval/threshold from env if not provided
    default_threshold = int(os.getenv('SCRAPE_INTERVAL_MINUTES', os.getenv('DEFAULT_THRESHOLD_MINUTES', '60')))
    time_threshold_minutes = time_threshold_minutes or default_threshold
    if url:
        results = _run_scrape_for_url(time_threshold_minutes, url)
        # save results to JSON
        with open('final_enriched_output.json', 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        return {"count": len(results), "output_file": "final_enriched_output.json"}
    # If no url provided, run for the default 3 sites
    urls = [urlLA, urlSF, urlSac]
    all_results = []
    for u in urls:
        try:
            res = _run_scrape_for_url(time_threshold_minutes, u)
            all_results.extend(res)
        except Exception as e:
            print(f"[ERROR] scraping {u}: {e}")
    with open('final_enriched_output.json', 'w', encoding='utf-8') as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    return {"count": len(all_results), "output_file": "final_enriched_output.json"}


_scheduler_thread = None
_scheduler_stop = threading.Event()


def _scheduler_loop():
    interval = int(os.getenv('SCRAPE_INTERVAL_MINUTES', os.getenv('DEFAULT_THRESHOLD_MINUTES', '60')))
    print(f"[SCHEDULER] starting loop with interval {interval} minutes")
    while not _scheduler_stop.is_set():
        try:
            print('[SCHEDULER] running scheduled scrape for all sites')
            # run with threshold == interval
            for u in [urlLA, urlSF, urlSac]:
                try:
                    _run_scrape_for_url(interval, u)
                except Exception as e:
                    print(f"[SCHEDULER] error scraping {u}: {e}")
        except Exception as e:
            print(f"[SCHEDULER] unexpected error: {e}")
        # wait interval minutes, but wake up early if stopping
        for _ in range(interval * 6):
            if _scheduler_stop.wait(10):
                break


@app.on_event('startup')
def _start_scheduler():
    global _scheduler_thread
    # Check if scheduler is enabled via environment variable
    scheduler_enabled = os.getenv('ENABLE_SCHEDULER', 'true').lower() in ('true', '1', 'yes')
    if not scheduler_enabled:
        print('[SCHEDULER] disabled via ENABLE_SCHEDULER environment variable')
        return
    if _scheduler_thread is None or not _scheduler_thread.is_alive():
        _scheduler_stop.clear()
        _scheduler_thread = threading.Thread(target=_scheduler_loop, daemon=True)
        _scheduler_thread.start()
        print('[SCHEDULER] enabled and started')


@app.on_event('shutdown')
def _stop_scheduler():
    _scheduler_stop.set()
    if _scheduler_thread is not None:
        _scheduler_thread.join(timeout=15)

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv('MAIN_SCRAPER_PORT', 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
