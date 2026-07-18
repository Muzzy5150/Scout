import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))

from seller_outreach import (
    SellerConversationService,
    SellerOutreachError,
    build_default_seller_message,
    extract_conversation_id_from_reply_address,
)


class FakeInsertResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class FakeUpdateResult:
    def __init__(self, modified_count=1):
        self.modified_count = modified_count


class FakeCollection:
    def __init__(self):
        self.docs = []
        self.counter = 0

    def insert_one(self, doc):
        self.counter += 1
        doc = dict(doc)
        doc.setdefault("_id", f"doc-{self.counter}")
        self.docs.append(doc)
        return FakeInsertResult(doc["_id"])

    def find_one(self, query):
        for doc in self.docs:
            if all(self._matches(doc, key, value) for key, value in query.items()):
                return doc
        return None

    def update_one(self, query, update):
        doc = self.find_one(query)
        if not doc:
            return FakeUpdateResult(0)
        if "$set" in update:
            doc.update(update["$set"])
        if "$push" in update:
            for key, value in update["$push"].items():
                doc.setdefault(key, []).append(value)
        return FakeUpdateResult(1)

    def _matches(self, doc, key, value):
        current = doc
        for part in key.split("."):
            if not isinstance(current, dict) or part not in current:
                return False
            current = current[part]
        return current == value


class FakeSmsClient:
    def __init__(self):
        self.sent = []

    def send_sms(self, to, body):
        self.sent.append({"to": to, "body": body})
        return {"provider": "twilio", "message_id": f"sms-{len(self.sent)}"}


class FakeEmailClient:
    def __init__(self):
        self.sent = []

    def send_email(self, to, subject, text, reply_to=None):
        self.sent.append({"to": to, "subject": subject, "text": text, "reply_to": reply_to})
        return {"provider": "sendgrid", "message_id": f"email-{len(self.sent)}"}


class FakeNotifier:
    def __init__(self):
        self.notifications = []

    def notify_buyer(self, user_id, subject, body):
        self.notifications.append({"user_id": user_id, "subject": subject, "body": body})
        return [{"channel": "test", "status": "sent"}]


class SellerOutreachTests(unittest.TestCase):
    def test_prepare_outreach_creates_draft_without_contacting_seller(self):
        conversations = FakeCollection()
        service = SellerConversationService(
            conversations_collection=conversations,
            sms_client=FakeSmsClient(),
            email_client=FakeEmailClient(),
            notifier=FakeNotifier(),
            reply_domain="reply.example.com",
        )
        listing = {
            "title": "Canon EOS RP Camera",
            "price": "$500",
            "source_url": "https://example.com/listing/1",
            "contact_info": {"phone": "+15551234567", "email": "seller@example.com"},
        }

        result = service.prepare_outreach(
            session_id="session-1",
            user_id="user-1",
            listing=listing,
            buyer_message="Hi, is this still available?",
            channels=["sms", "email"],
        )

        self.assertEqual(result["status"], "draft")
        self.assertEqual(len(conversations.docs), 1)
        self.assertEqual(conversations.docs[0]["status"], "draft")
        self.assertEqual(conversations.docs[0]["messages"], [])

    def test_send_approved_outreach_sends_sms_and_email_and_records_messages(self):
        conversations = FakeCollection()
        sms = FakeSmsClient()
        email = FakeEmailClient()
        service = SellerConversationService(conversations, sms, email, FakeNotifier(), "reply.example.com")
        draft = service.prepare_outreach(
            session_id="session-1",
            user_id="user-1",
            listing={
                "title": "MacBook Air M4",
                "price": "$929",
                "source_url": "https://example.com/listing/2",
                "contact_info": {"phone": "+15550001111", "email": "seller@example.com"},
            },
            buyer_message="Would you take $850 today?",
            channels=["sms", "email"],
        )

        result = service.send_approved_outreach(draft["conversation_id"])

        self.assertEqual(result["status"], "sent")
        self.assertEqual(len(sms.sent), 1)
        self.assertEqual(sms.sent[0]["to"], "+15550001111")
        self.assertEqual(len(email.sent), 1)
        self.assertEqual(email.sent[0]["reply_to"], f"lead-{draft['conversation_id']}@reply.example.com")
        stored = conversations.find_one({"_id": draft["conversation_id"]})
        self.assertEqual(stored["status"], "sent")
        self.assertEqual(len(stored["messages"]), 2)

    def test_sms_reply_is_stored_and_notifies_buyer(self):
        conversations = FakeCollection()
        notifier = FakeNotifier()
        service = SellerConversationService(conversations, FakeSmsClient(), FakeEmailClient(), notifier, "reply.example.com")
        draft = service.prepare_outreach(
            session_id="session-1",
            user_id="user-1",
            listing={"title": "Desk", "contact_info": {"phone": "+15550002222"}},
            buyer_message="Is the desk available?",
            channels=["sms"],
        )
        service.send_approved_outreach(draft["conversation_id"])

        result = service.handle_sms_reply(
            from_number="+15550002222",
            to_number="+15559998888",
            body="Yes, still available.",
            provider_message_id="SM123",
        )

        self.assertEqual(result["status"], "reply_recorded")
        stored = conversations.find_one({"_id": draft["conversation_id"]})
        self.assertEqual(stored["messages"][-1]["direction"], "inbound")
        self.assertEqual(stored["messages"][-1]["body"], "Yes, still available.")
        self.assertEqual(len(notifier.notifications), 1)
        self.assertIn("Yes, still available.", notifier.notifications[0]["body"])

    def test_email_reply_id_parser_accepts_lead_address(self):
        self.assertEqual(
            extract_conversation_id_from_reply_address("lead-abc123@reply.example.com"),
            "abc123",
        )

    def test_default_message_rejects_missing_contact_info(self):
        with self.assertRaises(SellerOutreachError):
            SellerConversationService(FakeCollection(), FakeSmsClient(), FakeEmailClient(), FakeNotifier(), "reply.example.com").prepare_outreach(
                session_id="session-1",
                user_id="user-1",
                listing={"title": "No Contact"},
                buyer_message="Hello",
                channels=["sms"],
            )

    def test_default_message_mentions_listing_without_overpromising(self):
        message = build_default_seller_message(
            {"title": "Canon EOS RP", "price": "$500", "source_url": "https://example.com/listing"},
            "Is this available?",
        )
        self.assertIn("Canon EOS RP", message)
        self.assertIn("Is this available?", message)
        self.assertNotIn("guaranteed", message.lower())


if __name__ == "__main__":
    unittest.main()
