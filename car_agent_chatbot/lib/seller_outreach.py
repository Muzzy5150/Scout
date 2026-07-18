"""Seller outreach workflow for approved marketplace conversations.

This module deliberately separates drafting from sending. The app can prepare a
message for the buyer to review, then only contact the seller after explicit
approval. It supports SMS and email providers via small adapter interfaces, and
stores all inbound/outbound messages in MongoDB-compatible collections.
"""

from __future__ import annotations

import os
import re
import uuid
from datetime import datetime, timezone
from email.utils import parseaddr
from typing import Any, Iterable


class SellerOutreachError(Exception):
    """Raised when seller outreach cannot be prepared or sent safely."""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_channels(channels: Iterable[str] | None, contact_info: dict[str, Any]) -> list[str]:
    requested = [str(channel).lower() for channel in (channels or [])]
    if not requested:
        requested = []
        if contact_info.get("phone"):
            requested.append("sms")
        if contact_info.get("email"):
            requested.append("email")
    valid = []
    for channel in requested:
        if channel not in {"sms", "email"}:
            raise SellerOutreachError(f"Unsupported outreach channel: {channel}")
        if channel == "sms" and not contact_info.get("phone"):
            raise SellerOutreachError("Seller phone number is required for SMS outreach.")
        if channel == "email" and not contact_info.get("email"):
            raise SellerOutreachError("Seller email is required for email outreach.")
        if channel not in valid:
            valid.append(channel)
    if not valid:
        raise SellerOutreachError("Listing has no usable seller phone or email contact info.")
    return valid


def build_default_seller_message(listing: dict[str, Any], buyer_message: str | None = None) -> str:
    title = listing.get("title") or "your listing"
    price = listing.get("price")
    source_url = listing.get("source_url") or listing.get("url")
    lines = [f"Hi, I'm interested in {title}."]
    if price:
        lines.append(f"I saw it listed for {price}.")
    if buyer_message:
        lines.append(str(buyer_message).strip())
    else:
        lines.append("Is it still available?")
    if source_url:
        lines.append(f"Listing: {source_url}")
    lines.append("Thanks!")
    return "\n".join(line for line in lines if line)


def extract_conversation_id_from_reply_address(address: str) -> str | None:
    """Extract abc123 from lead-abc123@reply.example.com."""
    parsed = parseaddr(address or "")[1]
    local = parsed.split("@", 1)[0]
    match = re.match(r"^lead-([A-Za-z0-9_.-]+)$", local)
    return match.group(1) if match else None


def get_nested(doc: dict[str, Any], dotted: str) -> Any:
    current: Any = doc
    for part in dotted.split("."):
        if not isinstance(current, dict):
            return None
        current = current.get(part)
    return current


class TwilioSmsClient:
    def __init__(self, account_sid: str | None = None, auth_token: str | None = None, from_number: str | None = None):
        self.account_sid = account_sid or os.getenv("TWILIO_ACCOUNT_SID")
        self.auth_token = auth_token or os.getenv("TWILIO_AUTH_TOKEN")
        self.api_key_sid = os.getenv("TWILIO_API_KEY_SID")
        self.api_key_secret = os.getenv("TWILIO_API_KEY_SECRET")
        self.from_number = from_number or os.getenv("TWILIO_PHONE_NUMBER")

    def send_sms(self, to: str, body: str) -> dict[str, Any]:
        has_api_key = self.api_key_sid and self.api_key_secret
        if not self.account_sid or not (self.auth_token or has_api_key) or not self.from_number:
            raise SellerOutreachError("Twilio SMS credentials are not configured.")
        from twilio.rest import Client

        client = (
            Client(self.api_key_sid, self.api_key_secret, self.account_sid)
            if has_api_key
            else Client(self.account_sid, self.auth_token)
        )
        message = client.messages.create(
            from_=self.from_number,
            to=to,
            body=body,
        )
        return {"provider": "twilio", "message_id": message.sid}


class SendGridEmailClient:
    def __init__(self, api_key: str | None = None, from_email: str | None = None):
        self.api_key = api_key or os.getenv("SENDGRID_API_KEY")
        self.from_email = from_email or os.getenv("SENDGRID_FROM_EMAIL")

    def send_email(self, to: str, subject: str, text: str, reply_to: str | None = None) -> dict[str, Any]:
        if not self.api_key or not self.from_email:
            raise SellerOutreachError("SendGrid email credentials are not configured.")
        try:
            from sendgrid import SendGridAPIClient
            from sendgrid.helpers.mail import Email, Mail, ReplyTo, To
        except ImportError as exc:
            raise SellerOutreachError("sendgrid package is not installed.") from exc

        message = Mail(from_email=Email(self.from_email), to_emails=To(to), subject=subject, plain_text_content=text)
        if reply_to:
            message.reply_to = ReplyTo(reply_to)
        response = SendGridAPIClient(self.api_key).send(message)
        return {"provider": "sendgrid", "status_code": response.status_code, "message_id": response.headers.get("X-Message-Id")}


class BuyerNotifier:
    def __init__(self, users_collection=None, sms_client=None, email_client=None, default_email: str | None = None, default_phone: str | None = None):
        self.users_collection = users_collection
        self.sms_client = sms_client
        self.email_client = email_client
        self.default_email = default_email or os.getenv("BUYER_NOTIFY_EMAIL")
        self.default_phone = default_phone or os.getenv("BUYER_NOTIFY_PHONE") or os.getenv("TO_NUMBER")

    def notify_buyer(self, user_id: str | None, subject: str, body: str) -> list[dict[str, Any]]:
        user = None
        if user_id and self.users_collection is not None:
            try:
                user = self.users_collection.find_one({"_id": user_id}) or self.users_collection.find_one({"id": user_id})
            except Exception:
                user = None
        email = (user or {}).get("email") or self.default_email
        phone = (user or {}).get("phone") or self.default_phone
        results = []
        if phone and self.sms_client:
            results.append({"channel": "sms", **self.sms_client.send_sms(phone, f"{subject}\n{body}")})
        if email and self.email_client:
            results.append({"channel": "email", **self.email_client.send_email(email, subject, body)})
        return results


class SellerConversationService:
    def __init__(self, conversations_collection, sms_client, email_client, notifier, reply_domain: str | None):
        self.conversations = conversations_collection
        self.sms_client = sms_client
        self.email_client = email_client
        self.notifier = notifier
        self.reply_domain = reply_domain or os.getenv("SENDGRID_INBOUND_DOMAIN")

    def prepare_outreach(self, session_id: str, user_id: str | None, listing: dict[str, Any], buyer_message: str | None, channels: list[str] | None = None) -> dict[str, Any]:
        contact_info = listing.get("contact_info") or {}
        selected_channels = normalize_channels(channels, contact_info)
        message = build_default_seller_message(listing, buyer_message)
        conversation_id = uuid.uuid4().hex
        doc = {
            "_id": conversation_id,
            "session_id": session_id,
            "user_id": user_id,
            "listing": listing,
            "seller": {
                "phone": contact_info.get("phone"),
                "email": contact_info.get("email"),
            },
            "channels": selected_channels,
            "draft_message": message,
            "messages": [],
            "status": "draft",
            "created_at": now_iso(),
            "updated_at": now_iso(),
            "reply_to": f"lead-{conversation_id}@{self.reply_domain}" if self.reply_domain else None,
            "requires_user_approval": True,
        }
        self.conversations.insert_one(doc)
        return {"status": "draft", "conversation_id": conversation_id, "message": message, "channels": selected_channels}

    def send_approved_outreach(self, conversation_id: str) -> dict[str, Any]:
        conversation = self.conversations.find_one({"_id": conversation_id})
        if not conversation:
            raise SellerOutreachError("Conversation not found.")
        if conversation.get("status") not in {"draft", "send_failed"}:
            raise SellerOutreachError(f"Conversation cannot be sent from status {conversation.get('status')}.")
        body = conversation["draft_message"]
        listing_title = get_nested(conversation, "listing.title") or "marketplace listing"
        sent_messages = []
        try:
            if "sms" in conversation.get("channels", []):
                result = self.sms_client.send_sms(conversation["seller"]["phone"], body)
                sent_messages.append({"direction": "outbound", "channel": "sms", "body": body, "sent_at": now_iso(), "provider": result})
            if "email" in conversation.get("channels", []):
                result = self.email_client.send_email(
                    conversation["seller"]["email"],
                    f"Interested in {listing_title}",
                    body,
                    reply_to=conversation.get("reply_to"),
                )
                sent_messages.append({"direction": "outbound", "channel": "email", "body": body, "sent_at": now_iso(), "provider": result})
            for msg in sent_messages:
                self.conversations.update_one({"_id": conversation_id}, {"$push": {"messages": msg}})
            self.conversations.update_one({"_id": conversation_id}, {"$set": {"status": "sent", "updated_at": now_iso(), "sent_at": now_iso()}})
            return {"status": "sent", "conversation_id": conversation_id, "sent_count": len(sent_messages)}
        except Exception as exc:
            self.conversations.update_one({"_id": conversation_id}, {"$set": {"status": "send_failed", "updated_at": now_iso(), "last_error": str(exc)}})
            raise

    def handle_sms_reply(self, from_number: str, to_number: str, body: str, provider_message_id: str | None = None) -> dict[str, Any]:
        conversation = self.conversations.find_one({"seller.phone": from_number, "status": "sent"})
        if not conversation:
            conversation = self.conversations.find_one({"seller.phone": from_number})
        return self._record_inbound_reply(conversation, "sms", body, {"from": from_number, "to": to_number, "message_id": provider_message_id})

    def handle_email_reply(self, to_address: str, from_email: str, subject: str, body: str) -> dict[str, Any]:
        conversation_id = extract_conversation_id_from_reply_address(to_address)
        conversation = self.conversations.find_one({"_id": conversation_id}) if conversation_id else None
        return self._record_inbound_reply(conversation, "email", body, {"from": from_email, "to": to_address, "subject": subject})

    def _record_inbound_reply(self, conversation: dict[str, Any] | None, channel: str, body: str, provider: dict[str, Any]) -> dict[str, Any]:
        if not conversation:
            raise SellerOutreachError("No matching seller conversation found for inbound reply.")
        message = {"direction": "inbound", "channel": channel, "body": body, "received_at": now_iso(), "provider": provider}
        self.conversations.update_one({"_id": conversation["_id"]}, {"$push": {"messages": message}, "$set": {"status": "seller_replied", "updated_at": now_iso(), "last_reply_at": now_iso()}})
        title = get_nested(conversation, "listing.title") or "your listing inquiry"
        subject = f"Seller replied: {title}"
        notification_body = f"Seller replied via {channel}:\n\n{body}"
        notifications = self.notifier.notify_buyer(conversation.get("user_id"), subject, notification_body)
        return {"status": "reply_recorded", "conversation_id": conversation["_id"], "notifications": notifications}
