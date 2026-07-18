# call_manager.py
import os
import time
import logging
from bson import ObjectId
import certifi
from elevenlabs import ElevenLabs
from elevenlabs.conversational_ai.conversation import ConversationInitiationData
from pymongo import MongoClient
from datetime import datetime, timedelta

# Configure logging
logger = logging.getLogger(__name__)


class CallManager:
    def __init__(self, api_key: str, mongo_uri: str, mongo_db: str, cars_collection: str, calls_collection: str):
        logger.info("Initializing CallManager...")
        logger.info(f"MongoDB URI configured: {bool(mongo_uri)}")
        logger.info(f"Database: {mongo_db}")
        logger.info(f"Cars Collection: {cars_collection}")
        logger.info(f"Calls Collection: {calls_collection}")
        
        # ElevenLabs client
        self.client = ElevenLabs(api_key=api_key)
        logger.info("✅ ElevenLabs client initialized")

        # MongoDB client
        mongo_client = MongoClient(mongo_uri, tlsCAFile=certifi.where())
        self.cars_collection = mongo_client[mongo_db][cars_collection]   # lead data (cars/listings)
        self.calls_collection = mongo_client[mongo_db][calls_collection] # calls log
        logger.info("✅ MongoDB client initialized")

    def get_next_lead(self):
        """Fetch one lead with status='pending_call', valid phone, and whose
        reschedule_time (if any) is in the past.  The filter is applied at the
        database level so a single snoozed lead never blocks other ready leads."""
        logger.info("Querying MongoDB for leads with status='pending_call' and valid phone...")

        now_iso = datetime.now().isoformat()
        query = {
            "status": "pending_call",
            "contact_info.phone": {"$exists": True, "$ne": ""},
            "$or": [
                {"reschedule_time": {"$exists": False}},
                {"reschedule_time": None},
                {"reschedule_time": {"$lte": now_iso}},
            ],
        }
        logger.info(f"Query: {query}")

        lead = self.cars_collection.find_one(query)

        if not lead:
            logger.info("No leads found matching criteria")
            return None

        logger.info(f"✅ Returning lead {lead['_id']} for calling")
        return lead

    def requeue_lead(
        self,
        lead_id: ObjectId,
        reschedule_time: str = None,
        default_reschedule_hours: float = 1.0,
        max_retries: int = 5,
    ):
        """Re-queue a lead for a future call attempt.

        Increments the ``call_attempts`` counter.  When that counter reaches
        *max_retries* the lead is permanently flagged as ``call_failed`` so it
        is never dialled again.  Otherwise the lead stays in
        ``status='pending_call'`` with a future ``reschedule_time`` so the
        main loop naturally skips it until the time arrives.

        Parameters
        ----------
        reschedule_time:
            ISO-8601 datetime string returned by the LLM.  If *None* or in the
            past the default delay of *default_reschedule_hours* is used.
        default_reschedule_hours:
            Hours from now to schedule the retry when no explicit time is given.
        max_retries:
            Maximum number of call attempts before permanently giving up.
        """
        lead = self.cars_collection.find_one({"_id": lead_id}, {"call_attempts": 1})
        attempts = (lead.get("call_attempts") or 0) + 1 if lead else 1

        if attempts >= max_retries:
            logger.warning(
                f"⛔ Lead {lead_id} has reached max retries ({max_retries}). "
                "Marking as 'call_failed'."
            )
            self.cars_collection.update_one(
                {"_id": lead_id},
                {"$set": {"status": "call_failed", "call_attempts": attempts}},
            )
            return

        # Ensure the reschedule_time is always strictly in the future.
        effective_reschedule = None
        if reschedule_time:
            try:
                rt_dt = datetime.fromisoformat(reschedule_time)
                if rt_dt > datetime.now():
                    effective_reschedule = reschedule_time
            except Exception:
                pass

        if not effective_reschedule:
            effective_reschedule = (
                datetime.now() + timedelta(hours=default_reschedule_hours)
            ).isoformat()

        logger.info(
            f"📅 Requeueing lead {lead_id} "
            f"(attempt {attempts}/{max_retries}) "
            f"with reschedule_time={effective_reschedule}"
        )
        self.cars_collection.update_one(
            {"_id": lead_id},
            {
                "$set": {
                    "status": "pending_call",
                    "reschedule_time": effective_reschedule,
                    "call_attempts": attempts,
                }
            },
        )

    def mark_lead_contacted(self, lead_id: ObjectId):
        """Mark lead as contacted by updating status to 'called' and notification_sent to true."""
        logger.info(f"Marking lead {lead_id} as contacted...")
        
        result = self.cars_collection.update_one(
            {"_id": lead_id},
            {
                "$set": {
                    "status": "called",
                    "notification_sent": True,
                    "contacted_at": datetime.now().isoformat()
                }
            }
        )
        
        logger.info(f"✅ Update result - Matched: {result.matched_count}, Modified: {result.modified_count}")

    def set_reschedule_time(self, lead_id: ObjectId, reschedule_time: str):
        """Set the reschedule time for a lead."""
        logger.info(f"Setting reschedule time for lead {lead_id}: {reschedule_time}")
        
        result = self.cars_collection.update_one(
            {"_id": lead_id},
            {"$set": {"reschedule_time": reschedule_time}}
        )
        
        logger.info(f"✅ Reschedule time set - Matched: {result.matched_count}, Modified: {result.modified_count}")

    def save_call_data(self, call_data: dict):
        """Save final call data to the calls collection."""
        logger.info("Saving call data to calls collection...")
        logger.info(f"Conversation ID: {call_data.get('conversation_id')}")
        
        try:
            # Add timestamp if not present
            if "created_at" not in call_data:
                call_data["created_at"] = datetime.now().isoformat()
            
            # Use conversation_id as unique identifier, update or insert
            result = self.calls_collection.update_one(
                {"conversation_id": call_data.get("conversation_id")},
                {"$set": call_data},
                upsert=True
            )
            logger.info(f"✅ Call data saved - Matched: {result.matched_count}, Modified: {result.modified_count}, Upserted: {result.upserted_id}")
            return result
        except Exception as e:
            logger.error(f"❌ Error saving call data: {str(e)}", exc_info=True)
            return None

    def format_to_e164(self, phone_number: str) -> str:
        """
        Convert phone number to E.164 format (international standard).
        
        Args:
            phone_number: Phone number in various formats
            
        Returns:
            Phone number in E.164 format (+[country_code][number]) or None if invalid
            
        Examples:
            US: "(555) 123-4567" -> "+15551234567"
            US: "555-123-4567" -> "+15551234567"
            US: "+1 555 123 4567" -> "+15551234567"
            Pakistan: "+92 336 5028311" -> "+923365028311"
            UK: "+44 20 7946 0958" -> "+442079460958"
            
        E.164 Format Rules:
            - Must start with +
            - Followed by country code (1-3 digits)
            - Followed by subscriber number
            - Total length: 8-15 digits (excluding +)
            - No spaces, dashes, or other characters
        """
        logger.info(f"Formatting phone number: '{phone_number}'")
        
        if not phone_number:
            logger.warning("Phone number is empty or None")
            return None
        
        # Remove all non-digit characters except leading +
        cleaned = ""
        for i, char in enumerate(phone_number):
            if char.isdigit():
                cleaned += char
            elif char == '+' and i == 0:
                cleaned += char
        
        logger.info(f"After cleaning: '{cleaned}'")
        
        # Ensure it starts with +
        if not cleaned.startswith('+'):
            # If no country code provided, check length and assume US (+1) if 10 digits
            if len(cleaned) == 10 and cleaned.isdigit():
                logger.info(f"No country code detected, assuming US number (+1)")
                cleaned = f"+1{cleaned}"
            else:
                logger.error(f"⚠️ Phone number missing '+' country code and not a 10-digit US number: {phone_number}")
                return None
        
        # Extract digits only (remove the +)
        digits_only = cleaned[1:] if cleaned.startswith('+') else cleaned
        
        # Validate it's all digits
        if not digits_only.isdigit():
            logger.error(f"⚠️ Phone number contains invalid characters after cleaning: {phone_number}")
            return None
        
        # Validate E.164 length (8-15 digits, excluding the +)
        if len(digits_only) < 8 or len(digits_only) > 15:
            logger.error(f"⚠️ Invalid phone number length: {len(digits_only)} digits (E.164 requires 8-15 digits)")
            logger.error(f"   Original: {phone_number} -> Cleaned: {cleaned}")
            return None
        
        # Build final E.164 format
        e164_number = f"+{digits_only}"
        
        logger.info(f"✅ Formatted to E.164: {phone_number} -> {e164_number}")
        return e164_number

    def start_call(self, agent_id: str, agent_phone_number_id: str, lead: dict):
        """Initiates outbound call using lead data and returns conversation_id."""
        logger.info("="*60)
        logger.info("STARTING OUTBOUND CALL")
        logger.info("="*60)
        
        # Extract phone plus generic item info. Vehicle variables remain for existing ElevenLabs agents.
        raw_number = lead["contact_info"]["phone"]
        dynamic_vars = {
            "car__make": lead.get("make"),
            "car__model": lead.get("model_name"),
            "car__year": lead.get("model_year"),
            "item__title": lead.get("title"),
            "item__category": lead.get("category", "general"),
            "item__price": lead.get("price"),
            "item__condition": lead.get("condition"),
            "item__source": lead.get("source", "craigslist"),
        }
        
        logger.info(f"Item: {dynamic_vars['item__title']} ({dynamic_vars['item__category']})")
        logger.info(f"Raw phone number: '{raw_number}'")
        
        if not raw_number:
            logger.error(f"❌ No phone number for {dynamic_vars['item__title']}")
            return None
        
        # Convert to E.164 format for US numbers (+1XXXXXXXXXX)
        updated_number = self.format_to_e164(raw_number)
        
        if not updated_number:
            logger.error(f"❌ Invalid phone format: {raw_number}")
            return None
        
        # Prepare ElevenLabs request with properly formatted number
        logger.info(f"Creating ElevenLabs conversation with:")
        logger.info(f"  - Agent ID: {agent_id}")
        logger.info(f"  - Phone Number ID: {agent_phone_number_id}")
        logger.info(f"  - To Number: {updated_number}")
        logger.info(f"  - Dynamic Vars: {dynamic_vars}")
        
        try:
            conversation_data = ConversationInitiationData(dynamic_variables=dynamic_vars)
            response = self.client.conversational_ai.twilio.outbound_call(
                agent_id=agent_id,
                agent_phone_number_id=agent_phone_number_id,
                to_number=updated_number,
                conversation_initiation_client_data=conversation_data,
            )

            logger.info(f"☎️ ElevenLabs API Response: {response}")
            
            # Check if call was successful
            if not response.success:
                logger.error(f"❌ Call failed: {response.message}")
                
                # Check for common errors
                if "not allowed to call" in str(response.message).lower():
                    logger.error("⚠️ TWILIO ERROR: Phone number is not allowed")
                    logger.error("   This usually means:")
                    logger.error("   1. The number is fake/invalid (e.g., +15551234567)")
                    logger.error("   2. Geo-permissions are not enabled for this country")
                    logger.error("   3. The Twilio phone number doesn't have permission to call this number")
                    logger.error("")
                    logger.error("   💡 FIX: Use a REAL phone number for testing (your own number)")
                elif "geo permissions" in str(response.message).lower():
                    logger.error("⚠️ TWILIO ERROR: Geo-permissions issue")
                    logger.error("   Go to Twilio Console > Phone Numbers > Geo Permissions")
                    logger.error(f"   Enable the country for: {updated_number}")
                
                return None
            
            if not response.conversation_id:
                logger.error("❌ No conversation ID returned from ElevenLabs")
                return None
            
            logger.info(f"✅ Call started successfully!")
            logger.info(f"Conversation ID: {response.conversation_id}")
            logger.info(f"Call SID: {response.call_sid}")
            logger.info("="*60)
            return response.conversation_id
            
        except Exception as e:
            logger.error(f"❌ ElevenLabs API error: {str(e)}", exc_info=True)
            return None

    def track_conversation(self, conv_id: str, lead_id: ObjectId, lead: dict = None, poll_interval: int = 5):
        """Poll conversation status, store in calls collection (with foreign key to listing).
        If status stays 'initiated' > 15s, mark as missed call.
        """
        initiated_since = None  # track when we first saw "initiated"

        while True:
            convo = self.client.conversational_ai.conversations.get(conversation_id=conv_id)
            print(f"Convo.status: {convo.status}")

            snapshot = self._extract_conversation(convo)
            snapshot["lead_id"] = lead_id  # foreign key to listing
            
            # Add region from lead if available
            if lead and "region" in lead:
                snapshot["region"] = lead["region"]
                print(f"📍 Added region to call snapshot: {lead['region']}")

            if convo.status == "initiated":
                if initiated_since is None:
                    initiated_since = time.time()  # mark start time
                elif time.time() - initiated_since > 30:
                    # Assume user didn’t pick up
                    snapshot["transcript"] = "User did not pick up the call."
                    snapshot["status"] = "missed"
                    self.calls_collection.update_one(
                        {"conversation_id": conv_id},
                        {"$set": snapshot},
                        upsert=True
                    )
                    print("❌ User did not pick up (initiated > 15s)")
                    return snapshot
            else:
                initiated_since = None  # reset if status changes

            # Store snapshot in calls collection
            self.calls_collection.update_one(
                {"conversation_id": conv_id},
                {"$set": snapshot},
                upsert=True
            )

            if convo.status == "done":
                print("✅ Call ended")
                return snapshot

            print(f"⏳ Call still active, checking again in {poll_interval}s...")
            time.sleep(poll_interval)

    def _extract_conversation(self, convo):
        """Convert convo object into JSON-serializable dict."""
        result = {
            "conversation_id": convo.conversation_id,
            "call_status": getattr(convo, "status", None),
            "transcript": [],
            "meeting_time": None,
            "meeting_date": None,
            "meeting_location": None,
            "call_duration_secs": None,
            "transcript_summary": None,
            "call_summary_title": None,
            "call_label": None,
        }

        # Transcript
        try:
            for turn in convo.transcript:
                role = getattr(turn, "role", "unknown")
                msg = getattr(turn, "message", None)
                if msg:
                    result["transcript"].append({"role": role, "message": msg})
        except Exception:
            pass

        # Meeting details
        try:
            data_results = getattr(convo.analysis, "data_collection_results", {})
            if hasattr(data_results, "get"):
                if "meeting__time" in data_results:
                    result["meeting_time"] = getattr(data_results["meeting__time"], "value", None)
                if "meeting__date" in data_results:
                    result["meeting_date"] = getattr(data_results["meeting__date"], "value", None)
                if "meeting__location" in data_results:
                    result["meeting_location"] = getattr(data_results["meeting__location"], "value", None)
        except Exception:
            pass

        # Call duration
        try:
            result["call_duration_secs"] = getattr(convo.metadata, "call_duration_secs", None)
        except Exception:
            pass

        # Summary
        try:
            result["transcript_summary"] = getattr(convo.analysis, "transcript_summary", None)
            result["call_summary_title"] = getattr(convo.analysis, "call_summary_title", None)
        except Exception:
            pass

        return result
