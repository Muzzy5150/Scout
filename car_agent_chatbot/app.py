"""
Car Chatbot - Production API Version
Standalone chatbot API without WhatsApp/Twilio integration
Provides endpoints for frontend to send and receive messages
"""

import logging
import json
import uuid
import re
import threading
from queue import Queue
from datetime import datetime, UTC
import certifi
from flask import Flask, request, jsonify, Response  # ===== SSE: Added Response import =====
from flask_cors import CORS
from collections import defaultdict
from pymongo import MongoClient
from bson import ObjectId
from openai import OpenAI
import requests as http_requests

from lib import (
    Config,
    OpenAIParser,
    ScraperClient,
    MessageFormatter,
    ConversationManager
)
from lib.seller_outreach import (
    BuyerNotifier,
    SellerConversationService,
    SellerOutreachError,
    SendGridEmailClient,
    TwilioSmsClient,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for frontend

# Initialize clients
openai_parser = None
openai_client = None
scraper_client = None
mongo_client = None
mongo_db = None
appointments_collection = None
listings_collection = None  # Scraper's listings collection for direct DB queries
users_collection = None
chat_sessions_collection = None  # NEW: Store chat sessions per user
search_status_collection = None  # NEW: Track background search status
search_results_collection = None  # NEW: Store search results incrementally
messages_collection = None  # NEW: Store all chat messages for persistence
seller_conversations_collection = None  # Seller outreach + inbound reply history
conversation_manager = None  # New: conversational AI manager
seller_conversation_service = None

# Background search tracking
active_searches = {}  # {session_id: {'thread': thread_obj, 'queue': queue_obj, 'status': 'running'}}
active_searches_lock = threading.Lock()

# In-memory conversation storage for active sessions (use MongoDB for persistence)
conversations = defaultdict(list)  # {session_id: [messages]}

# Session state tracking for car selections
session_state = defaultdict(dict)  # {session_id: {'last_results': [], 'awaiting_selection': bool}}


def initialize_clients():
    """Initialize all client instances"""
    global openai_parser, openai_client, scraper_client, mongo_client, mongo_db, appointments_collection, listings_collection, users_collection, chat_sessions_collection, conversation_manager
    global search_status_collection, search_results_collection, messages_collection, seller_conversations_collection, seller_conversation_service
    
    openai_parser = OpenAIParser(Config.OPENAI_API_KEY)
    openai_client = OpenAI(api_key=Config.OPENAI_API_KEY)
    scraper_client = ScraperClient(Config.SCRAPER_ENDPOINT)
    conversation_manager = ConversationManager(Config.OPENAI_API_KEY)  # New
    
    # Initialize MongoDB
    mongo_client = MongoClient(Config.MONGODB_URI, tlsCAFile=certifi.where())
    mongo_db = mongo_client[Config.MONGODB_DATABASE]
    appointments_collection = mongo_db[Config.MONGODB_COLLECTION]
    users_collection = mongo_db["users"]
    chat_sessions_collection = mongo_db["chat_sessions"]  # Store chat history
    search_status_collection = mongo_db["search_status"]  # Track search progress
    search_results_collection = mongo_db["search_results"]  # Store incremental results
    messages_collection = mongo_db["messages"]  # Store all individual messages
    seller_conversations_collection = mongo_db["seller_conversations"]
    seller_conversation_service = SellerConversationService(
        conversations_collection=seller_conversations_collection,
        sms_client=TwilioSmsClient(),
        email_client=SendGridEmailClient(),
        notifier=BuyerNotifier(
            users_collection=users_collection,
            sms_client=TwilioSmsClient(),
            email_client=SendGridEmailClient(),
        ),
        reply_domain=Config.SENDGRID_INBOUND_DOMAIN,
    )
    
    # Connect to the scraper's listings collection for direct DB queries
    listings_db = mongo_client[Config.LISTINGS_DB]
    listings_collection = listings_db[Config.LISTINGS_COLLECTION]
    
    logging.info(f"Config.MONGODB_URI: {Config.MONGODB_URI}")
    logger.info(f"Connected to MongoDB: {Config.MONGODB_DATABASE}.{Config.MONGODB_COLLECTION}")
    logger.info(f"Connected to listings DB: {Config.LISTINGS_DB}.{Config.LISTINGS_COLLECTION}")
    logger.info(f"Chat sessions collection: {Config.MONGODB_DATABASE}.chat_sessions")
    logger.info(f"Search tracking collections initialized (search_status, search_results)")
    logger.info(f"Messages collection initialized (messages)")
    logger.info(f"Calling Agent URL: {Config.CALLING_AGENT_URL}")


def save_message_to_db(session_id, user_id, role, content, metadata=None, is_final=False):
    """
    Save individual message to MongoDB messages collection
    
    Args:
        session_id: Session identifier
        user_id: User's MongoDB ObjectId or identifier
        role: 'user' or 'assistant'
        content: Message text content
        metadata: Optional dict with additional data (listing info, type, etc.)
        is_final: Boolean flag indicating if this is the final message in a sequence
    
    Returns:
        Inserted message ID or None if error
    """
    try:
        if not user_id or not session_id:
            logger.warning(f"Cannot save message: missing user_id={user_id} or session_id={session_id}")
            return None
        
        message_doc = {
            "session_id": session_id,
            "user_id": user_id,
            "role": role,  # 'user' or 'assistant'
            "content": content,
            "metadata": metadata or {},
            "is_final": is_final,  # Flag to indicate if more messages are expected
            "timestamp": datetime.now(UTC)
        }
        
        result = messages_collection.insert_one(message_doc)
        logger.info(f"[DB-MESSAGE] Saved {role} message to MongoDB (is_final={is_final}, session={session_id})")
        return result.inserted_id
        
    except Exception as e:
        logger.error(f"[DB-MESSAGE] Error saving message to MongoDB: {str(e)}")
        return None


def load_user_session(session_id, user_id):
    """
    Load chat session from MongoDB for a specific user
    
    Args:
        session_id: Session identifier
        user_id: User's MongoDB ObjectId or identifier
        
    Returns:
        List of messages or empty list
    """
    try:
        if not user_id:
            logger.warning("No user_id provided, cannot load session")
            return []
        
        session = chat_sessions_collection.find_one({
            "session_id": session_id,
            "user_id": user_id
        })
        
        if session:
            messages = session.get('messages', [])
            # Limit to last 30 messages
            messages = messages[-30:]
            logger.info(f"Loaded {len(messages)} messages for session {session_id} (user: {user_id})")
            return messages
        else:
            logger.info(f"No existing session found for {session_id} (user: {user_id})")
            return []
    except Exception as e:
        logger.error(f"Error loading session from MongoDB: {str(e)}")
        return []


def save_user_session(session_id, user_id, messages):
    """
    Save chat session to MongoDB for a specific user
    
    Args:
        session_id: Session identifier
        user_id: User's MongoDB ObjectId or identifier
        messages: List of message dictionaries
    """
    try:
        if not user_id:
            logger.warning("No user_id provided, cannot save session")
            return
        
        # Limit to last 30 messages before saving
        messages_to_save = messages[-30:]
        
        chat_sessions_collection.update_one(
            {"session_id": session_id, "user_id": user_id},
            {
                "$set": {
                    "session_id": session_id,
                    "user_id": user_id,
                    "messages": messages_to_save,
                    "last_updated": datetime.now(UTC).isoformat()
                }
            },
            upsert=True
        )
        logger.info(f"Saved {len(messages_to_save)} messages for session {session_id} (user: {user_id})")
    except Exception as e:
        logger.error(f"Error saving session to MongoDB: {str(e)}")


def delete_user_session(session_id, user_id):
    """
    Delete chat session from MongoDB for a specific user
    
    Args:
        session_id: Session identifier
        user_id: User's MongoDB ObjectId or identifier
        
    Returns:
        bool: True if deleted, False otherwise
    """
    try:
        if not user_id:
            logger.warning("No user_id provided, cannot delete session")
            return False
        
        result = chat_sessions_collection.delete_one({
            "session_id": session_id,
            "user_id": user_id
        })
        
        if result.deleted_count > 0:
            logger.info(f"Deleted session {session_id} for user {user_id}")
            return True
        else:
            logger.info(f"No session found to delete: {session_id} (user: {user_id})")
            return False
    except Exception as e:
        logger.error(f"Error deleting session from MongoDB: {str(e)}")
        return False


def add_message_to_conversation(session_id, role, content, metadata=None, user_id=None, is_final=False):
    """
    Add a message to conversation history and persist to MongoDB
    
    Args:
        session_id: Unique session identifier
        role: 'user' or 'assistant'
        content: Message content
        metadata: Optional metadata (filters, results count, etc.)
        user_id: User's identifier for MongoDB persistence
        is_final: Boolean flag indicating if this is the final message in a sequence
    """
    message = {
        'id': str(uuid.uuid4()),
        'role': role,
        'content': content,
        'timestamp': datetime.now(UTC).isoformat(),
        'metadata': metadata or {},
        'is_final': is_final
    }
    
    # Add to in-memory cache
    conversations[session_id].append(message)
    
    # Limit in-memory to 30 messages
    if len(conversations[session_id]) > 30:
        conversations[session_id] = conversations[session_id][-30:]
    
    # Persist to MongoDB if user_id provided
    if user_id:
        save_user_session(session_id, user_id, conversations[session_id])
        # ALSO save to messages collection for individual message tracking
        save_message_to_db(session_id, user_id, role, content, metadata, is_final)
    
    logger.info(f"Added {role} message to session {session_id} (user: {user_id}, is_final: {is_final})")


# ========== BACKGROUND SEARCH WORKER FUNCTIONS ==========

def background_search_worker(session_id, user_id, filter_json, result_queue):
    """
    Background thread that runs car search independently of SSE connection.
    Stores results in MongoDB as they arrive so user can retrieve them later.
    
    Args:
        session_id: Session identifier
        user_id: User identifier  
        filter_json: Search filters
        result_queue: Queue to put results for any active SSE listeners
    """
    logger.info(f"[BG-WORKER-{session_id}] Starting background search")
    
    try:
        # Update search status to 'in_progress'
        search_status_collection.update_one(
            {'session_id': session_id, 'user_id': user_id},
            {
                '$set': {
                    'status': 'in_progress',
                    'started_at': datetime.now(UTC),
                    'filter_json': filter_json,
                    'results_count': 0
                }
            },
            upsert=True
        )
        
        results_count = 0
        
        # Run the search
        for event in scraper_client.search_cars_streaming(filter_json, max_results=Config.MAX_RESULTS_PER_REGION):
            event_type = event.get('type')
            
            if event_type == 'status':
                # Store status update
                status_msg = f"🔍 {event['message']}"
                result_doc = {
                    'session_id': session_id,
                    'user_id': user_id,
                    'type': 'status',
                    'message': status_msg,
                    'region': event.get('region'),
                    'timestamp': datetime.now(UTC)
                }
                search_results_collection.insert_one(result_doc)
                
                # Also queue for any active listeners
                result_queue.put({'type': 'status', 'message': status_msg, 'region': event.get('region')})
                
            elif event_type == 'listing':
                # Enrich and store listing
                results_count += 1
                raw_listing = event['data']
                
                try:
                    enriched_json = enrich_car_data_with_llm(raw_listing)
                    enriched_dict = json.loads(enriched_json)
                except Exception as enrich_error:
                    logger.error(f"[BG-WORKER-{session_id}] Enrichment failed: {str(enrich_error)}")
                    enriched_dict = raw_listing
                
                # Format listing message
                region = event.get('region', 'Unknown')
                listing_msg = MessageFormatter.format_single_listing(enriched_dict, results_count, region)
                
                # Store in MongoDB
                result_doc = {
                    'session_id': session_id,
                    'user_id': user_id,
                    'type': 'listing',
                    'message': listing_msg,
                    'data': enriched_dict,
                    'count': results_count,
                    'region': region,
                    'timestamp': datetime.now(UTC)
                }
                search_results_collection.insert_one(result_doc)
                
                # Update search status count
                search_status_collection.update_one(
                    {'session_id': session_id, 'user_id': user_id},
                    {'$set': {'results_count': results_count}}
                )
                
                # Also add to conversation history (persisted)
                add_message_to_conversation(session_id, 'assistant', listing_msg, {
                    'type': 'listing',
                    'data': enriched_dict,
                    'count': results_count,
                    'region': region
                }, user_id=user_id, is_final=False)  # More listings may be coming
                
                # Queue for active listeners
                result_queue.put({
                    'type': 'listing',
                    'message': listing_msg,
                    'data': enriched_dict,
                    'count': results_count,
                    'region': region
                })
                
                # Store in session state for selection
                if session_id not in session_state:
                    session_state[session_id] = {}
                if 'last_results' not in session_state[session_id]:
                    session_state[session_id]['last_results'] = []
                session_state[session_id]['last_results'].append(enriched_dict)
                
            elif event_type == 'error':
                error_message = event.get('message', 'Unknown error')
                result_queue.put({'type': 'error', 'message': error_message})
                
            elif event_type == 'complete':
                total = event.get('total', results_count)
                logger.info(f"[BG-WORKER-{session_id}] Search complete with {total} results")
                
                # Final summary message
                if total > 0:
                    summary_msg = f"✅ *Search complete!* Found {total} listing{'s' if total != 1 else ''}.\n\nPlease select a car by entering its number (1, 2, 3, etc.)"
                else:
                    summary_msg = "😔 *No listings found* matching your criteria.\n\nTry adjusting your search filters."
                
                # Store completion message
                result_doc = {
                    'session_id': session_id,
                    'user_id': user_id,
                    'type': 'complete',
                    'message': summary_msg,
                    'total': total,
                    'timestamp': datetime.now(UTC)
                }
                search_results_collection.insert_one(result_doc)
                
                add_message_to_conversation(session_id, 'assistant', summary_msg, {
                    'type': 'complete',
                    'total': total
                }, user_id=user_id, is_final=True)  # Search is complete
                
                # Update search status to completed
                search_status_collection.update_one(
                    {'session_id': session_id, 'user_id': user_id},
                    {
                        '$set': {
                            'status': 'completed',
                            'completed_at': datetime.now(UTC),
                            'results_count': total
                        }
                    }
                )
                
                # Update session state
                if session_id in session_state:
                    session_state[session_id]['awaiting_selection'] = True if total > 0 else False
                
                # Queue for active listeners
                result_queue.put({'type': 'complete', 'message': summary_msg, 'total': total})
                break
        
        logger.info(f"[BG-WORKER-{session_id}] Background search completed successfully")
        
    except Exception as e:
        logger.error(f"[BG-WORKER-{session_id}] Error in background search: {str(e)}")
        # Mark as failed
        search_status_collection.update_one(
            {'session_id': session_id, 'user_id': user_id},
            {
                '$set': {
                    'status': 'failed',
                    'error': str(e),
                    'failed_at': datetime.now(UTC)
                }
            }
        )
        result_queue.put({'type': 'error', 'message': f"Search failed: {str(e)}"})
    
    finally:
        # Clean up from active searches
        with active_searches_lock:
            if session_id in active_searches:
                del active_searches[session_id]
        logger.info(f"[BG-WORKER-{session_id}] Worker thread finished")


def start_background_search(session_id, user_id, filter_json):
    """
    Start a background search thread that continues even if SSE disconnects.
    
    Args:
        session_id: Session identifier
        user_id: User identifier
        filter_json: Search filters
        
    Returns:
        Queue: Queue object to receive search events
    """
    result_queue = Queue()
    
    # Start background thread
    worker_thread = threading.Thread(
        target=background_search_worker,
        args=(session_id, user_id, filter_json, result_queue),
        daemon=True  # Thread will exit when main program exits
    )
    worker_thread.start()
    
    # Track active search
    with active_searches_lock:
        active_searches[session_id] = {
            'thread': worker_thread,
            'queue': result_queue,
            'status': 'running',
            'started_at': datetime.now(UTC)
        }
    
    logger.info(f"[BG-SEARCH] Started background search for session {session_id}")
    return result_queue


def get_search_status(session_id, user_id):
    """
    Check if there's an ongoing or completed search for this session.
    
    Args:
        session_id: Session identifier
        user_id: User identifier
        
    Returns:
        dict: Search status info or None
    """
    try:
        status_doc = search_status_collection.find_one({
            'session_id': session_id,
            'user_id': user_id
        })
        return status_doc
    except Exception as e:
        logger.error(f"Error fetching search status: {str(e)}")
        return None


def load_search_results(session_id, user_id, since_timestamp=None):
    """
    Load stored search results from MongoDB.
    Useful for resuming when user returns to page.
    
    Args:
        session_id: Session identifier
        user_id: User identifier
        since_timestamp: Optional - only load results after this timestamp
        
    Returns:
        list: List of result documents
    """
    try:
        query = {
            'session_id': session_id,
            'user_id': user_id
        }
        
        if since_timestamp:
            query['timestamp'] = {'$gt': since_timestamp}
        
        results = list(search_results_collection.find(query).sort('timestamp', 1))
        logger.info(f"Loaded {len(results)} stored results for session {session_id}")
        return results
    except Exception as e:
        logger.error(f"Error loading search results: {str(e)}")
        return []

# ========== END BACKGROUND SEARCH WORKER FUNCTIONS ==========


def enrich_car_data_with_llm(data):
    """
    Use LLM to extract and normalize car data from raw scraper results
    
    Args:
        data: Raw car data dictionary from scraper
        
    Returns:
        str: JSON string with enriched car data
    """
    system_prompt = """You are an information extraction assistant.
Your task is to take an input JSON object with keys like title, price, description, vin, image_url, post_time, and contact_info. 

1. Always output a JSON object with this exact structure:
{
  "title": string,
  "price": string,
  "description": string,
  "vin": string,
  "make": string,
  "model_name": string,
  "model_year": number,
  "State": string,
  "image_url": string,
  "post_time": string,
  "odometer_miles": number,
  "contact_info": {
      "phone": string,
      "email": string,
      "other": [string]
  },
  "auto_vin_data_raw": JsonObject,
  "source_url": string
}

2. Look inside 'description' for hidden contact information such as phone numbers.
   - Convert numbers written in words (e.g., "five") into digits (e.g., "5").
   - Normalize phone numbers into standard format: (XXX) XXX-XXXX.
   - If no phone number is found, set "phone" to "".

3. If a value is missing in the input, try to extract it from the 'description' key if possible.
4. If still not found, return an empty string "" (for strings) or {} (for contact_info).
5. Do not add extra keys. Do not change the key names. Do not add explanations.
6. The states are only these 3 Los Angeles, San Francisco, Sacramento. they might come to you as 'State' or 'city' in the input. Normalize them to full names.they might come in different formats (e.g., "LA", "SF", "Sac","sfbay") or other variations. Always convert them to the full name.
7. Only output valid JSON."""
    
    user_prompt = f"""Here is the input data:
{json.dumps(data, indent=2)}"""
    
    completion = openai_client.chat.completions.create(
        model="gpt-4.1",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.1,
        response_format={"type": "json_object"}
    )
    
    return completion.choices[0].message.content


def enrich_results_with_llm(results):
    """
    Enrich scraper results using LLM to extract and normalize data
    
    Args:
        results: List of raw scraper results
        
    Returns:
        List of enriched results
    """
    enriched_results = []
    
    for result in results:
        try:
            logger.info(f"Enriching result: {result.get('title', 'Unknown')}")
            
            # Call LLM enrichment
            enriched_json_str = enrich_car_data_with_llm(result)
            
            # Parse the LLM response
            enriched_data = json.loads(enriched_json_str)
            
            # Merge with original data (keep original fields + add enriched ones)
            enriched_result = {**result, **enriched_data}
            enriched_results.append(enriched_result)
            
            logger.info(f"Successfully enriched: {enriched_data.get('make', '')} {enriched_data.get('model_name', '')}")
            
        except Exception as e:
            logger.error(f"Error enriching result: {str(e)}")
            # If enrichment fails, use original data
            enriched_results.append(result)
    
    return enriched_results


def insert_car_to_mongodb(car_data, session_id, user_region=None):
    """
    Insert selected car to MongoDB appointments collection
    
    Args:
        car_data: Enriched car data dictionary
        session_id: Session ID for tracking
        user_region: User's region from users collection
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Add metadata
        car_data['session_id'] = session_id
        car_data['created_at'] = datetime.now(UTC)
        car_data['status'] = 'pending_call'
        car_data['notification_sent'] = False
        
        # Add user region if provided
        if user_region:
            car_data['region'] = user_region
            logger.info(f"Added user region to appointment: {user_region}")
        
        # Insert into MongoDB
        result = appointments_collection.insert_one(car_data)
        logger.info(f"Inserted car appointment with ID: {result.inserted_id}")
        
        return True
    except Exception as e:
        logger.error(f"Error inserting to MongoDB: {str(e)}")
        return False


def is_selection_message(message):
    """
    Check if user message is a car selection (e.g., "1", "2", "3", "I want number 2", "the first one")
    
    Args:
        message: User's message
        
    Returns:
        int or None: Selected number if valid selection, None otherwise
    """
    message = message.strip().lower()
    
    # Direct number match
    if message.isdigit():
        return int(message)
    
    # Match ordinal numbers (1st, 2nd, 3rd, etc.)
    ordinal_match = re.search(r'(\d+)(?:st|nd|rd|th)', message)
    if ordinal_match:
        return int(ordinal_match.group(1))
    
    # Match word numbers (first, second, third, etc.)
    word_to_num = {
        'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5,
        'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5
    }
    for word, num in word_to_num.items():
        if word in message:
            return num
    
    # Match patterns like "I want 2", "number 3", "option 1", "pick 2", "choose 3"
    patterns = [
        r'\b(?:number|option|pick|choose|select|want|take|get|give)\s*(?:#|me)?\s*(\d+)',
        r'^(\d+)\s*(?:please|pls)?$',
        r'\b(?:i\s*want|i\'ll\s*take|give\s*me|get\s*me)\s*(?:number|option|the)?\s*(\d+)'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, message)
        if match:
            return int(match.group(1))
    
    return None


def handle_car_selection(session_id, selection_number, user_id=None, user_region=None):
    """
    Handle user's car selection
    
    Args:
        session_id: Session identifier
        selection_number: Selected car number (1-based)
        user_id: User's identifier for MongoDB persistence
        user_region: User's region from users collection
        
    Returns:
        dict: Response with status and message
    """
    try:
        # Get last results from session state
        last_results = session_state[session_id].get('last_results', [])
        
        if not last_results:
            error_msg = "❓ *No search results found*\n\nPlease search for cars first before making a selection."
            add_message_to_conversation(session_id, 'assistant', error_msg, user_id=user_id, is_final=True)
            return {
                'status': 'error',
                'message': error_msg
            }
        
        # Validate selection
        if selection_number < 1 or selection_number > len(last_results):
            error_msg = f"❌ *Invalid selection*\n\nPlease select a number between 1 and {len(last_results)}."
            add_message_to_conversation(session_id, 'assistant', error_msg, user_id=user_id, is_final=True)
            return {
                'status': 'error',
                'message': error_msg
            }
        
        # Get selected car (convert to 0-based index)
        selected_car = last_results[selection_number - 1]
        
        # Add selection message to conversation
        add_message_to_conversation(
            session_id,
            'user',
            f"I want car #{selection_number}",
            {'type': 'selection', 'selection': selection_number},
            user_id=user_id,
            is_final=True
        )
        
        # Check if car has a phone number
        contact_phone = selected_car.get('contact_info', {}).get('phone', '').strip()
        if not contact_phone:
            error_msg = f"""⚠️ *No phone number available*

Unfortunately, this car listing doesn't have a phone number for us to call. 

📧 *Email only:* {selected_car.get('contact_info', {}).get('email', 'N/A')}

Please select a different car, or you can reach out to the seller directly via email."""
            
            add_message_to_conversation(session_id, 'assistant', error_msg, user_id=user_id, is_final=True)
            return {
                'status': 'error',
                'message': error_msg
            }
        
        # Dispatch call to the calling agent's /call endpoint
        call_payload = {
            "lead": {
                **selected_car,
                "session_id": session_id,
                "user_id": user_id,
                "user_region": user_region
            }
        }
        
        call_success = False
        try:
            call_url = f"{Config.CALLING_AGENT_URL}/call"
            logger.info(f"[CALL-DISPATCH] Posting to calling agent: {call_url}")
            resp = http_requests.post(call_url, json=call_payload, timeout=10)
            if resp.status_code in (200, 202):
                call_success = True
                logger.info(f"[CALL-DISPATCH] Calling agent accepted: {resp.status_code}")
            else:
                logger.error(f"[CALL-DISPATCH] Calling agent error: {resp.status_code} {resp.text}")
        except Exception as call_err:
            logger.error(f"[CALL-DISPATCH] Failed to reach calling agent: {call_err}")
        
        if call_success:
            car_title = selected_car.get('title', 'Unknown Car')
            car_make = selected_car.get('make', '')
            car_model = selected_car.get('model_name', '')
            car_year = selected_car.get('model_year', '')
            car_price = selected_car.get('price', 'N/A')
            contact_phone_display = selected_car.get('contact_info', {}).get('phone', 'Not available')
            
            confirmation_msg = f"""✅ *Perfect! AI call initiated!*

📋 *Selected Car:*
{car_title}

• Make: {car_make}
• Model: {car_model}
• Year: {car_year}
• Price: {car_price}
• Contact: {contact_phone_display}

🤖 *Next Steps:*
Our AI calling agent is now dialling the seller to schedule a meeting for you. You'll receive an update once the appointment is confirmed!

Thank you for choosing this car! 🚗✨"""
            
            add_message_to_conversation(
                session_id,
                'assistant',
                confirmation_msg,
                {
                    'type': 'confirmation',
                    'car_id': str(selected_car.get('_id', '')),
                    'selected_car': selected_car
                },
                user_id=user_id,
                is_final=True
            )
            
            # Clear selection state
            session_state[session_id]['awaiting_selection'] = False
            
            return {
                'status': 'success',
                'message': confirmation_msg,
                'car_data': selected_car
            }
        else:
            error_msg = "❌ *Failed to initiate the call*\n\nThe calling agent is not reachable right now. Please try again or contact support."
            add_message_to_conversation(session_id, 'assistant', error_msg, user_id=user_id, is_final=True)
            return {
                'status': 'error',
                'message': error_msg
            }
    
    except Exception as e:
        logger.error(f"Error handling car selection: {str(e)}")
        error_msg = f"❌ *Error occurred*\n\n{str(e)}"
        add_message_to_conversation(session_id, 'assistant', error_msg, user_id=user_id, is_final=True)
        return {
            'status': 'error',
            'message': error_msg
        }


def _build_listings_query(filter_json, user_region=None):
    """Build a MongoDB query dict from LLM-extracted filters for the listings collection.

    Handles string-stored prices/mileage by using $regex where exact numeric
    comparison is not possible (prices like '$12,000' are stored as strings).
    For fields that are stored as numbers (model_year, odometer_miles) we can use
    direct numeric comparison.
    """
    query = {}
    conditions = []

    # Generic item query. `make_model` remains supported for legacy vehicle records.
    make_model = filter_json.get('query') or filter_json.get('make_model')
    if make_model and make_model not in (None, '', 'null'):
        # Split into words and match each against title
        words = [w.strip() for w in str(make_model).split() if w.strip()]
        for word in words:
            conditions.append({"title": {"$regex": word, "$options": "i"}})

    category = filter_json.get('category')
    if category and category not in ('general', 'all'):
        conditions.append({"category": {"$regex": f"^{category}$", "$options": "i"}})

    sources = filter_json.get('sources') or []
    if isinstance(sources, str):
        sources = [sources]
    if sources:
        conditions.append({"source": {"$in": [str(source).lower() for source in sources]}})

    condition = filter_json.get('condition')
    if condition:
        values = condition if isinstance(condition, list) else [condition]
        conditions.append({"condition": {"$in": values}})

    # Year range (model_year is stored as int)
    min_year = filter_json.get('min_year')
    max_year = filter_json.get('max_year')
    if min_year or max_year:
        year_q = {}
        if min_year:
            year_q["$gte"] = int(min_year)
        if max_year:
            year_q["$lte"] = int(max_year)
        if year_q:
            conditions.append({"model_year": year_q})

    # Mileage range (odometer_miles is stored as int/float or None)
    min_miles = filter_json.get('min_miles')
    max_miles = filter_json.get('max_miles')
    if min_miles or max_miles:
        miles_q = {}
        if min_miles:
            miles_q["$gte"] = int(min_miles)
        if max_miles:
            miles_q["$lte"] = int(max_miles)
        if miles_q:
            conditions.append({"odometer_miles": miles_q})

    # Region filter
    if user_region:
        conditions.append({"State": {"$regex": user_region, "$options": "i"}})

    if conditions:
        query["$and"] = conditions

    return query


def _clean_numeric_price(price_str):
    """Extract numeric value from a price string like '$12,000'."""
    if not price_str:
        return None
    if isinstance(price_str, (int, float)):
        return int(price_str)
    digits = ''.join(c for c in str(price_str) if c.isdigit())
    return int(digits) if digits else None


def _search_listings_db(filter_json, user_region=None, limit=5):
    """Query the listings collection directly and return matching cars.
    Applies post-query price filtering since price is stored as a string."""
    query = _build_listings_query(filter_json, user_region)
    logger.info(f"[DB-SEARCH] MongoDB query: {query}")

    # Fetch more than needed to allow for price filtering
    cursor = listings_collection.find(query).sort("created_at", -1).limit(limit * 3)
    results = list(cursor)
    logger.info(f"[DB-SEARCH] Raw results from DB: {len(results)}")

    # Post-filter by price (stored as string like '$12,000')
    min_price = filter_json.get('min_price')
    max_price = filter_json.get('max_price')
    if min_price or max_price:
        filtered = []
        for r in results:
            p = _clean_numeric_price(r.get('price'))
            if p is None:
                continue
            if min_price and p < int(min_price):
                continue
            if max_price and p > int(max_price):
                continue
            filtered.append(r)
        results = filtered
        logger.info(f"[DB-SEARCH] After price filter: {len(results)}")

    # Limit to requested count
    results = results[:limit]

    # Convert non-JSON-serializable types for safe json.dumps()
    for r in results:
        for key, val in list(r.items()):
            if isinstance(val, ObjectId):
                r[key] = str(val)
            elif isinstance(val, datetime):
                r[key] = val.isoformat()
        # Remove embedding from results sent to user (it's large)
        r.pop('embedding', None)

    return results


def handle_car_search_query(session_id, user_message, user_id=None, user_region=None):
    """
    Handle a car search query from user.
    
    New pipeline: LLM extracts structured filters → query listings DB → return top results.
    No scraper call needed - results come directly from the database.
    """
    try:
        # Add user message to conversation
        add_message_to_conversation(session_id, 'user', user_message, user_id=user_id, is_final=True)
        
        # Parse the message with OpenAI to extract structured filters
        filter_json = openai_parser.parse_car_search_query(user_message)
        
        if not filter_json:
            logger.warning("Failed to parse car search query")
            error_msg = "❓ *Couldn't understand your search*\n\nPlease try rephrasing your car search query."
            add_message_to_conversation(session_id, 'assistant', error_msg, user_id=user_id, is_final=True)
            return {
                'status': 'error',
                'message': error_msg
            }
        
        # VALIDATE: Check if filters have meaningful criteria
        has_make_model = (filter_json.get('query') or filter_json.get('make_model')) not in [None, '', 'null']
        has_year = filter_json.get('min_year') or filter_json.get('max_year')
        has_price = filter_json.get('min_price') or filter_json.get('max_price')
        has_miles = filter_json.get('min_miles') or filter_json.get('max_miles')
        has_body = filter_json.get('body')
        has_other_criteria = has_year or has_price or has_miles or has_body
        
        if not has_make_model and not has_other_criteria:
            clarification_msg = """I'd love to help you find an item! 🔎 I need a little more information to search effectively.

Please tell me:
• **Item** (e.g., "M2 MacBook Air", "Honda Civic", "office chair")
• **Category** (e.g., computers, cars, furniture, tools)
• **Price range** (e.g., "under $20,000")
• **Condition and location**

For example: "M2 MacBook Air under $700 near Oakland" or "Honda Civic 2015 under $15,000"

What specific item are you looking for?"""
            
            add_message_to_conversation(session_id, 'assistant', clarification_msg, user_id=user_id, is_final=True)
            return {
                'status': 'needs_clarification',
                'message': clarification_msg
            }
        
        logger.info("="*60)
        logger.info("EXTRACTED MARKETPLACE SEARCH FILTERS:")
        logger.info(json.dumps(filter_json, indent=2))
        logger.info("="*60)
        
        # ===== NEW: Query listings database directly =====
        results = _search_listings_db(filter_json, user_region, limit=5)
        
        if not results:
            no_results_msg = "😔 *No listings found* matching your criteria.\n\nTry adjusting your search — maybe a broader price range, different year, or different model.\n\nWhat else can I help you find?"
            add_message_to_conversation(session_id, 'assistant', no_results_msg, user_id=user_id, is_final=True)
            return {
                'status': 'success',
                'message': no_results_msg
            }
        
        header_msg = f"🔎 *Found {len(results)} listing{'s' if len(results) != 1 else ''}!*"
        footer_msg = "Select an item by entering its number. If the seller provides a phone number, the AI agent can call to request a meeting. 🤖📞"

        # Store header
        add_message_to_conversation(session_id, 'assistant', header_msg, {
            'type': 'search_header', 'count': len(results)
        }, user_id=user_id, is_final=False)

        # Store each listing individually so DB-loaded messages also render as cards
        for idx, car in enumerate(results, 1):
            region = car.get('State') or car.get('_region_name', '')
            listing_msg = MessageFormatter.format_single_listing(car, idx, region)
            add_message_to_conversation(session_id, 'assistant', listing_msg, {
                'type': 'listing',
                'data': car,
                'count': idx,
                'region': region
            }, user_id=user_id, is_final=False)

        # Store footer
        add_message_to_conversation(session_id, 'assistant', footer_msg, {
            'type': 'search_footer'
        }, user_id=user_id, is_final=True)

        # Store results in session state for selection
        session_state[session_id] = {
            'last_results': results,
            'awaiting_selection': True
        }

        return {
            'status': 'success',
            'type': 'search_results',
            'header': header_msg,
            'footer': footer_msg,
            'count': len(results),
            'results': results
        }
    
    except Exception as e:
        logger.error(f"Error handling car search query: {str(e)}")
        error_msg = f"❌ *Error occurred*\n\n{str(e)}"
        add_message_to_conversation(session_id, 'assistant', error_msg, user_id=user_id, is_final=True)
        return {
            'status': 'error',
            'message': error_msg
        }


@app.route('/message', methods=['POST', 'GET'])  # ===== SSE: Added GET for EventSource =====
def receive_message():
    """
    Endpoint to receive messages from frontend
    
    Expected JSON body:
    {
        "session_id": "unique-session-id",  // Optional, will be generated if not provided
        "message": "I want a honda civic 2015",
        "user_id": "user-mongodb-id"  // Optional, for region tracking
    }
    
    Returns:
    {
        "session_id": "unique-session-id",
        "status": "success" | "error",
        "response": "formatted response message",
        "count": 5,  // Number of results found (if applicable)
        "results": [],  // Array of car results (if applicable)
        "timestamp": "2024-01-08T12:00:00Z"
    }
    """
    try:
        # ===== SSE: Handle both POST (JSON) and GET (query params) =====
        if request.method == 'GET':
            # EventSource uses GET with query parameters
            logger.info("[SSE-ENDPOINT] GET request received (EventSource)")
            user_message = request.args.get('message', '').strip()
            session_id = request.args.get('session_id') or str(uuid.uuid4())
            user_id = request.args.get('user_id')
        else:
            # Regular POST request with JSON
            logger.info("[SSE-ENDPOINT] POST request received")
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'No JSON data provided'}), 400
            
            user_message = data.get('message', '').strip()
            session_id = data.get('session_id', str(uuid.uuid4()))
            user_id = data.get('user_id')
        
        logger.info(f"[SSE-ENDPOINT] Message: {user_message}")
        logger.info(f"[SSE-ENDPOINT] Session ID: {session_id}")
        logger.info(f"[SSE-ENDPOINT] User ID: {user_id}")
        # ============================================================
        
        if not user_message:
            return jsonify({'error': 'Message is required'}), 400
        
        # Fetch user region from users collection if user_id is provided
        user_region = None
        if user_id:
            try:
                from bson import ObjectId
                user = users_collection.find_one({"_id": ObjectId(user_id)})
                if user:
                    user_region = user.get('region')
                    logger.info(f"Fetched user region: {user_region} for user_id: {user_id}")
                else:
                    logger.warning(f"User not found with ID: {user_id}")
            except Exception as e:
                logger.error(f"Error fetching user region: {str(e)}")
        
        logger.info(f"Received message from session {session_id}: {user_message}")
        
        # Load conversation history from MongoDB if user_id provided
        if user_id and session_id:
            stored_messages = load_user_session(session_id, user_id)
            if stored_messages:
                conversations[session_id] = stored_messages
                logger.info(f"Loaded {len(stored_messages)} messages from MongoDB for session {session_id}")
        
        # Get conversation history for this session
        conversation_history = conversations.get(session_id, [])
        
        # STEP 1: Check if user is making a car selection (highest priority)
        selection_number = is_selection_message(user_message)
        
        if selection_number is not None:
            # Handle car selection (KEEP EXISTING LOGIC)
            logger.info(f"User selected car #{selection_number}")
            result = handle_car_selection(session_id, selection_number, user_id, user_region)
        else:
            # STEP 2: Classify user intent using conversational AI
            intent_result = conversation_manager.classify_intent(user_message, conversation_history)
            intent = intent_result.get('intent', 'unclear')
            is_car_related = intent_result.get('is_car_related', False)
            
            logger.info(f"Intent classified as: {intent} (car_related: {is_car_related})")
            
            # STEP 3: Handle based on intent
            if intent == 'greeting':
                # Handle greetings naturally
                response_msg = conversation_manager.handle_greeting()
                add_message_to_conversation(session_id, 'user', user_message, user_id=user_id, is_final=True)
                add_message_to_conversation(session_id, 'assistant', response_msg, user_id=user_id, is_final=True)
                result = {
                    'status': 'success',
                    'message': response_msg
                }
            
            elif intent == 'off_topic':
                # Politely decline non-car requests
                response_msg = conversation_manager.handle_off_topic(user_message)
                add_message_to_conversation(session_id, 'user', user_message, user_id=user_id, is_final=True)
                add_message_to_conversation(session_id, 'assistant', response_msg, user_id=user_id, is_final=True)
                result = {
                    'status': 'success',
                    'message': response_msg
                }
            
            elif intent == 'question':
                # Handle general questions about the service
                response_msg = conversation_manager.handle_question(user_message, conversation_history)
                add_message_to_conversation(session_id, 'user', user_message, user_id=user_id, is_final=True)
                add_message_to_conversation(session_id, 'assistant', response_msg, user_id=user_id, is_final=True)
                result = {
                    'status': 'success',
                    'message': response_msg
                }
            
            elif intent == 'car_search' or is_car_related:
                # STEP 4: Handle car search (KEEP EXISTING LOGIC)
                # Check if user has pending results and message is very short/ambiguous
                has_pending_results = session_state.get(session_id, {}).get('awaiting_selection', False)
                is_very_short = len(user_message.split()) <= 3
                
                if has_pending_results and is_very_short and not is_car_related:
                    logger.warning(f"User has pending results and sent short message: {user_message}")
                    # Use conversational AI to ask for clarification
                    clarification_msg = f"❓ *Did you mean to select a car?*\n\nI have {len(session_state[session_id].get('last_results', []))} cars ready for you. Please type the number (1, 2, 3...) or say 'I want number X' to select.\n\nOr, if you want to search for different cars, please describe what you're looking for!"
                    add_message_to_conversation(session_id, 'user', user_message, user_id=user_id, is_final=True)
                    add_message_to_conversation(session_id, 'assistant', clarification_msg, user_id=user_id, is_final=True)
                    result = {
                        'status': 'success',
                        'message': clarification_msg
                    }
                else:
                    # Perform car search (EXISTING LOGIC)
                    result = handle_car_search_query(session_id, user_message, user_id, user_region)
            
            else:
                # Unclear intent - ask for clarification naturally
                response_msg = """I'm not quite sure what you're looking for. 🤔

I can help you search for cars! Try telling me:
• What make/model you want (e.g., "Honda Civic")
• Your budget (e.g., "under $15,000")
• Year preferences (e.g., "2015 or newer")
• Any other requirements

What kind of car are you interested in?"""
                add_message_to_conversation(session_id, 'user', user_message, user_id=user_id, is_final=True)
                add_message_to_conversation(session_id, 'assistant', response_msg, user_id=user_id, is_final=True)
                result = {
                    'status': 'success',
                    'message': response_msg
                }
        
        # ========================= START: SSE RESPONSE FORMAT =========================
        # Always return SSE format when using GET (EventSource)
        if request.method == 'GET':
            logger.info("[SSE-ENDPOINT] Returning SSE stream response")
            
            # ===== CHECK IF RESULT IS A STREAMING GENERATOR =====
            if isinstance(result, dict) and result.get('streaming') and 'generator' in result:
                logger.info("[SSE-ENDPOINT] Detected streaming generator, forwarding events...")
                
                def forward_stream_events():
                    """Forward events from the generator to the frontend"""
                    event_count = 0
                    for event in result['generator']:
                        event_count += 1
                        event['session_id'] = session_id
                        event['timestamp'] = datetime.now(UTC).isoformat()
                        
                        # Save status messages to messages collection for persistence
                        if event.get('type') == 'status' and user_id:
                            status_msg = event.get('message', '')
                            status_metadata = {'type': 'status', 'region': event.get('region')}
                            # Status messages are not final - more events coming
                            add_message_to_conversation(session_id, 'assistant', status_msg, status_metadata, user_id=user_id, is_final=False)
                        
                        logger.info(f"[SSE-ENDPOINT] Forwarding event #{event_count}: {event.get('type')}")
                        yield f"data: {json.dumps(event)}\n\n"
                    
                    logger.info(f"[SSE-ENDPOINT] Finished forwarding {event_count} events")
                
                return Response(forward_stream_events(), mimetype='text/event-stream')
            
            # ===== REGULAR SINGLE RESPONSE =====
            else:
                def generate_sse_response():
                    # If this is a search_results response, emit individual listing events
                    if result.get('type') == 'search_results' and result.get('results'):
                        results_list = result['results']
                        logger.info(f"[SSE-ENDPOINT] Expanding {len(results_list)} listings into individual events")

                        # One event per listing (no header event — avoids premature connection close)
                        for idx, car in enumerate(results_list, 1):
                            region = car.get('State') or car.get('_region_name', '')
                            listing_msg = MessageFormatter.format_single_listing(car, idx, region)
                            event = {
                                'type': 'listing',
                                'session_id': session_id,
                                'message': listing_msg,
                                'data': car,
                                'count': idx,
                                'region': region,
                                'total': len(results_list),
                                'timestamp': datetime.now(UTC).isoformat()
                            }
                            logger.info(f"[SSE-ENDPOINT] Sending listing #{idx}: {car.get('title', 'Unknown')}")
                            yield f"data: {json.dumps(event)}\n\n"

                        # Complete event carries both footer text and total count
                        yield f"data: {json.dumps({'type': 'complete', 'session_id': session_id, 'message': result.get('footer', ''), 'total': len(results_list), 'timestamp': datetime.now(UTC).isoformat()})}\n\n"

                    else:
                        # Regular single response (greeting, question, etc.)
                        response_text = result.get('message') or result.get('response', 'No response')
                        event_data = {
                            'type': 'response',
                            'session_id': session_id,
                            'status': result.get('status', 'success'),
                            'response': response_text,
                            'timestamp': datetime.now(UTC).isoformat()
                        }
                        if 'instant_ack' in result:
                            event_data['instant_ack'] = result['instant_ack']
                        logger.info(f"[SSE-ENDPOINT] Sending event: {event_data['type']}")
                        yield f"data: {json.dumps(event_data)}\n\n"
                
                return Response(generate_sse_response(), mimetype='text/event-stream')
        # ========================= END: SSE RESPONSE FORMAT =========================
        
        # Regular JSON response for POST requests
        response = {
            'session_id': session_id,
            'status': result['status'],
            'response': result['message'],
            'timestamp': datetime.now(UTC).isoformat()
        }
        
        # Add optional fields if available
        if 'count' in result:
            response['count'] = result['count']
        if 'results' in result:
            response['results'] = result['results']
        if 'instant_ack' in result:
            response['instant_ack'] = result['instant_ack']
            logger.info(f"[RESPONSE] Including instant_ack: {result['instant_ack']}")
        
        logger.info(f"[RESPONSE] Final response keys: {list(response.keys())}")
        return jsonify(response), 200
        
    except Exception as e:
        logger.error(f"Error in receive_message endpoint: {str(e)}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@app.route('/messages/<session_id>', methods=['GET'])
def get_messages(session_id):
    """
    Endpoint to retrieve conversation history for a session
    
    Returns:
    {
        "session_id": "unique-session-id",
        "messages": [
            {
                "id": "msg-uuid",
                "role": "user" | "assistant",
                "content": "message content",
                "timestamp": "2024-01-08T12:00:00Z",
                "metadata": {}
            }
        ],
        "count": 5
    }
    """
    try:
        messages = conversations.get(session_id, [])
        
        return jsonify({
            'session_id': session_id,
            'messages': messages,
            'count': len(messages)
        }), 200
        
    except Exception as e:
        logger.error(f"Error in get_messages endpoint: {str(e)}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@app.route('/sessions', methods=['GET'])
def get_sessions():
    """
    Endpoint to retrieve all active session IDs
    
    Returns:
    {
        "sessions": ["session-id-1", "session-id-2"],
        "count": 2
    }
    """
    try:
        session_ids = list(conversations.keys())
        
        return jsonify({
            'sessions': session_ids,
            'count': len(session_ids)
        }), 200
        
    except Exception as e:
        logger.error(f"Error in get_sessions endpoint: {str(e)}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@app.route('/session/<session_id>', methods=['DELETE'])
def delete_session(session_id):
    """
    Endpoint to delete a conversation session from both memory and MongoDB
    
    Query params:
        user_id: User's identifier for MongoDB lookup
    
    Returns:
    {
        "status": "success",
        "message": "Session deleted"
    }
    """
    try:
        user_id = request.args.get('user_id')
        
        # Delete from MongoDB if user_id provided
        mongodb_deleted = False
        if user_id:
            mongodb_deleted = delete_user_session(session_id, user_id)
        
        # Delete from in-memory cache
        memory_deleted = False
        if session_id in conversations:
            del conversations[session_id]
            memory_deleted = True
            logger.info(f"Deleted session {session_id} from memory")
        
        # Also clear session state
        if session_id in session_state:
            del session_state[session_id]
        
        if mongodb_deleted or memory_deleted:
            return jsonify({
                'status': 'success',
                'message': f'Session deleted (MongoDB: {mongodb_deleted}, Memory: {memory_deleted})'
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'message': 'Session not found'
            }), 404
        
    except Exception as e:
        logger.error(f"Error in delete_session endpoint: {str(e)}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@app.route('/messages', methods=['GET'])
def get_messages_for_session():
    """
    Get all messages for a session from MongoDB
    
    Query parameters:
        session_id: Session identifier (required)
        user_id: User identifier (required)
        limit: Maximum number of messages to return (default: 30)
    
    Returns:
        JSON with messages array and metadata
    """
    try:
        session_id = request.args.get('session_id')
        user_id = request.args.get('user_id')
        limit = int(request.args.get('limit', 30))
        
        if not session_id or not user_id:
            return jsonify({
                'error': 'Missing required parameters',
                'message': 'Both session_id and user_id are required'
            }), 400
        
        logger.info(f"[GET-MESSAGES] Fetching messages for session {session_id}, user {user_id}")
        
        # Fetch messages from MongoDB, sorted by timestamp
        messages_cursor = messages_collection.find({
            'session_id': session_id,
            'user_id': user_id
        }).sort('timestamp', 1).limit(limit)
        
        messages = []
        for msg_doc in messages_cursor:
            # Convert to frontend-friendly format
            # Convert metadata dict to ensure no ObjectId values
            metadata = msg_doc.get('metadata', {})
            # Remove any ObjectId or non-serializable values from metadata
            safe_metadata = {}
            for key, value in metadata.items():
                if isinstance(value, dict):
                    # Keep dict but convert any ObjectId inside
                    safe_metadata[key] = {k: (str(v) if hasattr(v, '__class__') and v.__class__.__name__ == 'ObjectId' else v) for k, v in value.items()}
                elif hasattr(value, '__class__') and value.__class__.__name__ == 'ObjectId':
                    safe_metadata[key] = str(value)
                else:
                    safe_metadata[key] = value
            
            message = {
                'id': str(msg_doc.get('_id')),
                'role': msg_doc.get('role'),
                'content': msg_doc.get('content'),
                'timestamp': msg_doc.get('timestamp').isoformat() if msg_doc.get('timestamp') else None,
                'metadata': safe_metadata,
                'is_final': msg_doc.get('is_final', True)
            }
            messages.append(message)
        
        logger.info(f"[GET-MESSAGES] Returning {len(messages)} messages")
        
        # Check if last message has is_final=False (indicates loading should continue)
        should_show_loading = False
        if messages and not messages[-1].get('is_final', True):
            should_show_loading = True
        
        return jsonify({
            'status': 'success',
            'session_id': session_id,
            'messages': messages,
            'count': len(messages),
            'should_show_loading': should_show_loading
        }), 200
        
    except Exception as e:
        logger.error(f"[GET-MESSAGES] Error fetching messages: {str(e)}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


@app.route('/seller-outreach/prepare', methods=['POST'])
def prepare_seller_outreach():
    """Create a seller message draft. Does not contact the seller yet."""
    try:
        data = request.get_json() or {}
        session_id = data.get('session_id') or str(uuid.uuid4())
        user_id = data.get('user_id')
        listing = data.get('listing') or {}
        selection_number = data.get('selection_number')

        if selection_number is not None and not listing:
            last_results = session_state[session_id].get('last_results', [])
            selection_number = int(selection_number)
            if selection_number < 1 or selection_number > len(last_results):
                return jsonify({'status': 'error', 'message': 'Invalid listing selection number'}), 400
            listing = last_results[selection_number - 1]

        result = seller_conversation_service.prepare_outreach(
            session_id=session_id,
            user_id=user_id,
            listing=listing,
            buyer_message=data.get('message'),
            channels=data.get('channels'),
        )
        return jsonify(result), 201
    except SellerOutreachError as exc:
        return jsonify({'status': 'error', 'message': str(exc)}), 400
    except Exception as exc:
        logger.exception('[SELLER-OUTREACH] Failed to prepare outreach')
        return jsonify({'status': 'error', 'message': str(exc)}), 500


@app.route('/seller-outreach/<conversation_id>/send', methods=['POST'])
def send_seller_outreach(conversation_id):
    """Send a previously prepared seller draft after explicit buyer approval."""
    try:
        result = seller_conversation_service.send_approved_outreach(conversation_id)
        return jsonify(result), 200
    except SellerOutreachError as exc:
        return jsonify({'status': 'error', 'message': str(exc)}), 400
    except Exception as exc:
        logger.exception('[SELLER-OUTREACH] Failed to send approved outreach')
        return jsonify({'status': 'error', 'message': str(exc)}), 500


@app.route('/webhooks/twilio/sms', methods=['POST'])
def twilio_sms_reply_webhook():
    """Receive seller SMS replies from Twilio and notify the buyer."""
    try:
        result = seller_conversation_service.handle_sms_reply(
            from_number=request.form.get('From', ''),
            to_number=request.form.get('To', ''),
            body=request.form.get('Body', ''),
            provider_message_id=request.form.get('MessageSid'),
        )
        return jsonify(result), 200
    except SellerOutreachError as exc:
        return jsonify({'status': 'ignored', 'message': str(exc)}), 404
    except Exception as exc:
        logger.exception('[SELLER-OUTREACH] Twilio inbound SMS webhook failed')
        return jsonify({'status': 'error', 'message': str(exc)}), 500


@app.route('/webhooks/sendgrid/inbound', methods=['POST'])
def sendgrid_inbound_reply_webhook():
    """Receive seller email replies from SendGrid Inbound Parse and notify buyer."""
    try:
        result = seller_conversation_service.handle_email_reply(
            to_address=request.form.get('to', ''),
            from_email=request.form.get('from', ''),
            subject=request.form.get('subject', ''),
            body=request.form.get('text') or request.form.get('html') or '',
        )
        return jsonify(result), 200
    except SellerOutreachError as exc:
        return jsonify({'status': 'ignored', 'message': str(exc)}), 404
    except Exception as exc:
        logger.exception('[SELLER-OUTREACH] SendGrid inbound email webhook failed')
        return jsonify({'status': 'error', 'message': str(exc)}), 500


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now(UTC).isoformat(),
        'service': 'car-chatbot-api',
        'active_sessions': len(conversations)
    }), 200


@app.route('/test-search', methods=['POST'])
def test_search():
    """
    Test endpoint for manual filter testing
    
    Expected JSON body:
    {
        "filters": {
            "make_model": "honda civic",
            "min_year": 2015,
            ...
        }
    }
    """
    try:
        data = request.get_json()
        filters = data.get('filters', {})
        
        if not filters:
            return jsonify({'error': 'Filters are required'}), 400
        
        # Call scraper endpoint
        results_data = scraper_client.search_cars(
            filters,
            max_results=Config.MAX_RESULTS_PER_REGION
        )
        
        if results_data:
            return jsonify({
                'status': 'success',
                'count': results_data.get('count', 0),
                'results': results_data.get('results', [])
            }), 200
        else:
            return jsonify({
                'status': 'error',
                'message': 'Search failed'
            }), 500
        
    except Exception as e:
        logger.error(f"Error in test_search endpoint: {str(e)}")
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


def main():
    """Main entry point"""
    logger.info("="*60)
    logger.info("Car Chatbot - Production API Version")
    logger.info("="*60)
    
    # Validate OpenAI API key
    if not Config.OPENAI_API_KEY:
        logger.error("OpenAI API key not configured!")
        return
    
    # Log configuration
    logger.info(f"Flask Port: {Config.FLASK_PORT}")
    logger.info(f"Scraper Endpoint: {Config.SCRAPER_ENDPOINT}")
    logger.info(f"Max Results Per Region: {Config.MAX_RESULTS_PER_REGION}")
    logger.info("="*60)
    
    # Initialize all clients
    initialize_clients()
    logger.info("Clients initialized successfully")
    
    # Print API endpoints
    logger.info("")
    logger.info("📋 AVAILABLE API ENDPOINTS:")
    logger.info("")
    logger.info(f"  POST   /message              - Send a message to chatbot")
    logger.info(f"  GET    /messages/<session>   - Get conversation history")
    logger.info(f"  GET    /sessions             - Get all active sessions")
    logger.info(f"  DELETE /session/<session>    - Delete a session")
    logger.info(f"  GET    /health               - Health check")
    logger.info(f"  POST   /test-search          - Test search with filters")
    logger.info("")
    logger.info("="*60)
    
    # Start Flask app
    logger.info(f"Starting Flask server on http://0.0.0.0:{Config.FLASK_PORT}")
    app.run(host='0.0.0.0', port=Config.FLASK_PORT, debug=False)


if __name__ == '__main__':
    main()
