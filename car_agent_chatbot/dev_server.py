"""Dependency-free local Scout API used when production credentials are unavailable."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse
import json
import os
import time
import uuid


LISTINGS = [
    {"title": "2025 MacBook Air M4 · 1TB", "price": "$929", "category": "computers", "condition": "like new", "State": "Danville / San Ramon, CA", "image_url": "/listings/macbook-m4.jpg", "source": "craigslist", "source_url": "https://www.craigslist.org/view/d/san-ramon-2025-macbook-air-m4-13in-1tb/2wexm1zAnVTKACDEy8wHLr"},
    {"title": "Canon EOS RP Camera", "price": "$500", "category": "electronics", "condition": "excellent", "State": "Santa Rosa, CA", "image_url": "/listings/canon-rp.jpg", "source": "craigslist", "source_url": "https://sfbay.craigslist.org/nby/ele/d/santa-rosa-canon-eos-rp-camera/7940590048.html"},
    {"title": "Loveseat / Twin Bed", "price": "$120", "category": "furniture", "State": "San Francisco, CA", "image_url": "/listings/loveseat.jpg", "source": "craigslist", "source_url": "https://www.craigslist.org/view/d/san-francisco-loveseat-twin-bed/bijn2FDkeNX3fBmUnxJxrm"},
    {"title": "IKEA ÄSPERÖD Side Tables · Pair", "price": "$80", "category": "furniture", "State": "SOMA / South Beach, SF", "image_url": "/listings/side-tables.jpg", "source": "craigslist", "source_url": "https://www.craigslist.org/view/d/san-francisco-side-tables-end-tables/m1DVyQrifbC9n5bWzbv8Fa"},
    {"title": "85-inch Light Gray Sofa", "price": "$150", "category": "furniture", "State": "San Francisco, CA", "image_url": "/listings/sofa.jpg", "source": "craigslist", "source_url": "https://www.craigslist.org/view/d/san-francisco-85-single-sofa-in-light/dYkQ6f8UNHfoWm3WMppiFz"},
    {"title": "Canon EOS 60D + 18–135mm", "price": "$450", "category": "electronics", "State": "Oakland, CA", "image_url": "/listings/canon-60d.jpg", "source": "craigslist", "source_url": "https://sfbay.craigslist.org/eby/ele/d/oakland-canon-eos-60d-18mp-dslr-camera/7939646444.html"},
    {"title": "Outdoor Table & Benches Set", "price": "$100", "category": "furniture", "condition": "good", "State": "Corte Madera, CA", "image_url": "/listings/table-benches.jpg", "source": "craigslist", "source_url": "https://www.craigslist.org/view/d/corte-madera-table-benches-set/a2mZ8nSfaV6E3JJ9avwtsQ"},
    {"title": "Pottery Barn Storage Desk", "price": "$350", "category": "furniture", "State": "Oakland–Montclair, CA", "image_url": "/listings/pottery-desk.jpg", "source": "craigslist", "source_url": "https://www.craigslist.org/view/d/oakland-pottery-barn-storage-desk/khggMMnm1WwzNKj7oxoWVS"},
    {"title": "IKEA POÄNG Chair", "price": "$50", "category": "furniture", "State": "Pleasanton, CA", "image_url": "/listings/poeng-chair.jpg", "source": "craigslist", "source_url": "https://www.craigslist.org/view/d/pleasanton-ikea-poeng-chair/ju3P4VrJbnxzX1WS9n9mgm"},
]


def matching_listings(query):
    words = [word.lower() for word in query.replace('$', ' ').split() if len(word) > 2]
    matches = [item for item in LISTINGS if any(word in f"{item['title']} {item['category']} {item['State']}".lower() for word in words)]
    return (matches or LISTINGS)[:5]


class ScoutHandler(BaseHTTPRequestHandler):
    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        if parsed.path == "/health":
            return self.send_json({"status": "healthy", "mode": "local-demo"})
        if parsed.path == "/messages":
            return self.send_json({"messages": [], "count": 0, "should_show_loading": False})
        if parsed.path != "/message":
            return self.send_json({"error": "Not found"}, 404)

        query = params.get("message", [""])[0].strip()
        session_id = params.get("session_id", [""])[0] or str(uuid.uuid4())
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

        if not query:
            events = [{"type": "response", "response": "Tell me what item you want, your budget, and where you want to search.", "session_id": session_id}]
        elif query.lower() in {"hello", "hi", "hey"}:
            events = [{"type": "response", "response": "Hi! I’m Scout. Try asking for a laptop, camera, furniture, tools, or a used car.", "session_id": session_id}]
        else:
            matches = matching_listings(query)
            events = [{"type": "acknowledgment", "message": "Searching local Bay Area listings…", "session_id": session_id}]
            events += [{"type": "listing", "data": item, "count": index, "region": item["State"], "session_id": session_id} for index, item in enumerate(matches, 1)]
            events.append({"type": "complete", "total": len(matches), "message": "Showing local results.", "session_id": session_id})

        try:
            for event in events:
                self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
                self.wfile.flush()
                time.sleep(0.08)
        except (BrokenPipeError, ConnectionResetError):
            # SSE clients commonly disconnect when a request is replaced or the
            # page is refreshed. There is nothing left to send in that case.
            return

    def do_DELETE(self):
        self.send_json({"status": "success"})

    def log_message(self, fmt, *args):
        print(f"[Scout local API] {fmt % args}")


if __name__ == "__main__":
    port = int(os.getenv("CHATBOT_PORT", "5001"))
    print(f"Scout local API ready at http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), ScoutHandler).serve_forever()
