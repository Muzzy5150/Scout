import os
import time
import logging
import threading
from flask import Flask, request, jsonify
from flask_cors import CORS
from bson import ObjectId
from lib.call_manager import CallManager
from dotenv import load_dotenv
from lib.CallOutcomeEnrich import ClassifyCallOutcome

# Configure comprehensive logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

load_dotenv()

# Log environment variables (without exposing secrets)
logger.info("="*80)
logger.info("CALLING AGENT STARTING UP")
logger.info("="*80)
logger.info(f"MONGO_URI configured: {bool(os.getenv('MONGO_URI'))}")
logger.info(f"MONGO_DB_NAME: {os.getenv('MONGO_DB_NAME')}")
logger.info(f"MONGO_DB_CARS_APPOINTMENTS: {os.getenv('MONGO_DB_CARS_APPOINTMENTS')}")
logger.info(f"MONGO_DB_CALLS_COLLECTION: {os.getenv('MONGO_DB_CALLS_COLLECTION')}")
logger.info(f"ELEVENLABS_API_KEY configured: {bool(os.getenv('ELEVENLABS_API_KEY'))}")
logger.info(f"AGENT_ID: {os.getenv('AGENT_ID')}")
logger.info(f"AGENT_PHONE_NUMBER_ID: {os.getenv('AGENT_PHONE_NUMBER_ID')}")
logger.info("="*80)

call_mgr = CallManager(
    api_key=os.getenv("ELEVENLABS_API_KEY"),
    mongo_uri=os.getenv("MONGO_URI"),
    mongo_db=os.getenv("MONGO_DB_NAME"),
    cars_collection=os.getenv("MONGO_DB_CARS_APPOINTMENTS"),   # leads collection
    calls_collection=os.getenv("MONGO_DB_CALLS_COLLECTION")      # calls log
)

logger.info("CallManager initialized successfully")
logger.info("="*80)

# ========================= Flask App =========================
app = Flask(__name__)
CORS(app)


def _process_lead(lead):
    """Process a single lead: make the call, track, classify, and disposition.
    This is shared by both the background polling loop and the manual /call endpoint."""
    phone = lead.get("contact_info", {}).get("phone", "").strip()
    logger.info(f"📞 Extracted phone number: '{phone}'")

    if not phone:
        logger.warning(f"⚠️ Lead {lead['_id']} has no phone number. Marking as 'no_phone_found'...")
        call_mgr.cars_collection.update_one(
            {"_id": lead["_id"]},
            {"$set": {"status": "no_phone_found", "notification_sent": True}}
        )
        return {"status": "error", "message": "No phone number found on lead"}

    logger.info(f"☎️ Starting outbound call to {phone}...")

    conv_id = call_mgr.start_call(
        agent_id=os.getenv('AGENT_ID'),
        agent_phone_number_id=os.getenv('AGENT_PHONE_NUMBER_ID'),
        lead=lead
    )

    if not conv_id:
        logger.error(f"❌ Failed to start call for lead {lead['_id']}")
        call_mgr.requeue_lead(lead["_id"], default_reschedule_hours=1.0, max_retries=3)
        return {"status": "error", "message": "Failed to start call (API error)"}

    logger.info(f"✅ Call started! Conversation ID: {conv_id}")

    final_data = call_mgr.track_conversation(conv_id, lead["_id"], lead)

    if not final_data:
        logger.error("❌ No final data from call tracking.")
        call_mgr.requeue_lead(lead["_id"], default_reschedule_hours=1.0, max_retries=3)
        return {"status": "error", "message": "No tracking data returned"}

    logger.info("📊 CALL TRACKING COMPLETE")
    logger.info(f"Call Status: {final_data.get('call_status', 'N/A')}")
    logger.info(f"Duration: {final_data.get('call_duration_secs', 'N/A')} seconds")

    # Classify call outcome
    logger.info("🤖 Classifying call outcome with LLM...")
    results = ClassifyCallOutcome(final_data.get("transcript", []))
    logger.info(f"📋 Classification Result: {results.get('label', 'N/A')}")

    call_label = results.get("label")
    final_data["call_label"] = call_label
    reschedule_time = results.get("reschedule_time")

    # Save final call data to 'calls' collection
    call_mgr.save_call_data(final_data)

    # Disposition
    if call_label == "Success":
        call_mgr.mark_lead_contacted(lead["_id"])
        logger.info(f"✅ Lead {lead['_id']} marked as 'called' (meeting scheduled)")
    else:
        logger.info(f"📅 Non-success outcome ('{call_label}'). Requeueing...")
        call_mgr.requeue_lead(
            lead["_id"],
            reschedule_time=reschedule_time,
            default_reschedule_hours=1.0,
            max_retries=5,
        )

    return {
        "status": "success",
        "conversation_id": conv_id,
        "call_label": call_label,
        "call_duration_secs": final_data.get("call_duration_secs"),
    }


# ========================= Background Polling Loop =========================

def _polling_loop():
    """Existing auto-dial loop: polls for pending_call leads and processes them."""
    logger.info("🔄 Background polling loop started")
    while True:
        try:
            logger.info("🔄 Checking for next lead with status='pending_call'...")
            lead = call_mgr.get_next_lead()
            if not lead:
                logger.info("🔍 No pending_call leads found. Retrying in 10s...")
                time.sleep(10)
                continue

            logger.info("="*80)
            logger.info(f"✅ FOUND LEAD TO CALL!")
            logger.info(f"Lead ID: {lead['_id']}")
            logger.info(f"Make: {lead.get('make', 'N/A')}")
            logger.info(f"Model: {lead.get('model_name', 'N/A')}")
            logger.info(f"Year: {lead.get('model_year', 'N/A')}")
            logger.info(f"Price: {lead.get('price', 'N/A')}")
            logger.info("="*80)

            _process_lead(lead)

            logger.info("✅ CALL CYCLE COMPLETE - Looking for next lead...")
        except Exception as e:
            logger.error(f"❌ Error in polling loop: {e}", exc_info=True)
            time.sleep(10)


# ========================= Flask Endpoints =========================

@app.route('/call', methods=['POST'])
def manual_call():
    """Manual call endpoint. Accepts a marketplace listing with contact_info.
    and immediately initiates a call.

    Expected JSON body:
    {
        "lead": {
            "title": "2015 Honda Civic",
            "make": "Honda",
            "model_name": "Civic",
            "model_year": 2015,
            "price": "$12000",
            "contact_info": {"phone": "(555) 123-4567", "email": ""},
            "region": "Los Angeles",
            ... (any other listing fields)
        }
    }
    """
    data = request.get_json()
    if not data or 'lead' not in data:
        return jsonify({"status": "error", "message": "Missing 'lead' in request body"}), 400

    lead = data['lead']

    # Validate phone number
    phone = (lead.get("contact_info") or {}).get("phone", "").strip()
    if not phone:
        return jsonify({"status": "error", "message": "Lead has no phone number"}), 400

    # Ensure _id is an ObjectId if provided as string
    if '_id' in lead and isinstance(lead['_id'], str):
        try:
            lead['_id'] = ObjectId(lead['_id'])
        except Exception:
            pass

    # Insert into appointments collection so call records link properly
    from datetime import datetime, timezone as tz
    lead.setdefault('status', 'pending_call')
    lead.setdefault('notification_sent', False)
    lead.setdefault('created_at', datetime.now(tz.utc).replace(tzinfo=None).isoformat())

    if '_id' in lead:
        call_mgr.cars_collection.replace_one(
            {"_id": lead["_id"]}, lead, upsert=True
        )
    else:
        result = call_mgr.cars_collection.insert_one(lead)
        lead['_id'] = result.inserted_id

    logger.info(f"📞 Manual call requested for lead {lead.get('_id')}")

    # Process the call in a background thread so the HTTP response returns quickly
    def _call_worker():
        _process_lead(lead)

    thread = threading.Thread(target=_call_worker, daemon=True)
    thread.start()

    return jsonify({
        "status": "accepted",
        "message": "Call initiated. The AI agent is now calling the seller.",
        "lead_id": str(lead.get("_id", ""))
    }), 202


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "service": "calling-agent"}), 200


# ========================= Main Entry Point =========================

if __name__ == "__main__":
    CALLING_AGENT_PORT = int(os.getenv("CALLING_AGENT_PORT", 5002))

    # Start the background polling loop in a daemon thread
    polling_thread = threading.Thread(target=_polling_loop, daemon=True)
    polling_thread.start()
    logger.info(f"🚀 Background polling loop started as daemon thread")

    # Start Flask server
    logger.info(f"🌐 Starting Flask server on http://0.0.0.0:{CALLING_AGENT_PORT}")
    app.run(host='0.0.0.0', port=CALLING_AGENT_PORT, debug=False)
