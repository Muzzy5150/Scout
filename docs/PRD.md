# BuySellOS — Product Requirements Document

| Field | Value |
|---|---|
| **Product** | BuySellOS |
| **Domain** | buysellos.com |
| **Document type** | Product Requirements Document (PRD) |
| **Status** | Living document — reflects shipped functionality as of 2026-05-19 |
| **Audience** | Engineering, Product, Sales, Executive |
| **Owner** | AI Engineering |

---

## 1. Executive Summary

BuySellOS is a vertically-integrated, AI-driven used-car acquisition platform for independent dealerships in the United States. The system continuously discovers private-party vehicle listings, qualifies them, and deploys an autonomous AI voice agent to contact sellers and schedule in-person meetings on the dealer's behalf. Customers can also self-serve through a conversational web interface that surfaces matching inventory and triggers the same AI calling pipeline.

The product replaces an estimated 4–6 hours of daily manual work per dealer (browsing classifieds, dialing leads, leaving voicemails, scheduling visits) with a fully automated pipeline that operates 24/7.

---

## 2. Vision & Mission

**Vision**: To make every used-car purchase — buyer-side or dealer-side — a five-minute conversation instead of a multi-day chase.

**Mission**: Eliminate the manual labor of sourcing, qualifying, and contacting private-party sellers by combining real-time market scraping, LLM-driven qualification, and autonomous voice AI.

---

## 3. Problem Statement

Independent used-car dealers source inventory primarily from private-party classifieds (Craigslist, Facebook Marketplace, Offerup). The current workflow is:

1. Manually browse classifieds across multiple cities, multiple times per day
2. Manually screen each listing for fit (price, mileage, condition, contactability)
3. Cold-call sellers, often reaching voicemail or unresponsive numbers
4. Re-dial repeatedly to schedule a viewing
5. Manually track which leads were called, which agreed to meet, and which fell through

This workflow is high-volume, low-yield, and dominated by waiting and re-dialing. A dealer in a competitive market is forced to either underinvest in lead generation or hire dedicated junior staff to handle the funnel.

**BuySellOS automates steps 1 through 5 end-to-end.**

---

## 4. Goals & Success Metrics

### 4.1 Product goals (v1, current scope)

| Goal | Metric | Target |
|---|---|---|
| Automate lead discovery | New qualified leads per day per region | ≥ 30 |
| Reduce time-to-first-contact | Median minutes from listing to AI call | ≤ 15 min |
| Achieve high call connect rate | % of calls with seller pickup | ≥ 35% |
| Reliable meeting scheduling | % of connected calls that schedule a meeting | ≥ 25% |
| Dealer productivity | Hours/day saved per dealer vs manual workflow | ≥ 4 |
| Coverage | US metro markets actively scraped | 3 (LA, SF, Sacramento) |

### 4.2 Operational goals

- 99.5% uptime for the customer-facing chatbot and dealer dashboard
- < 5 second p95 response time for chatbot search queries
- Every AI call recorded, transcribed, and classified within 60 seconds of call completion
- Zero seller PII (phone numbers, emails) exposed outside authenticated dealer/admin sessions

---

## 5. Personas

### 5.1 Sarah — Independent Dealership Owner

- **Role**: Owner-operator of a 15-vehicle independent lot in Los Angeles
- **Goals**: Maintain inventory turnover; acquire vehicles 10–15% below market
- **Pain points**: Spends 3+ hrs/day on Craigslist; misses listings while sleeping; loses deals to faster competitors
- **Success criterion**: At least one viable acquisition meeting booked per day with zero manual outreach

### 5.2 Marcus — Acquisition Specialist (Dealer Staff)

- **Role**: Full-time staff at a multi-location dealership
- **Goals**: Hit a weekly quota of acquisition meetings
- **Pain points**: Repetitive cold-calling; managing a spreadsheet of who was called when
- **Success criterion**: Spends time only on calls where the seller has *already* agreed to a meeting

### 5.3 Jen — Retail Customer

- **Role**: Private buyer looking for a specific used vehicle
- **Goals**: Find a Honda Civic under $15K in the LA area without spending hours on Craigslist
- **Pain points**: Spam listings, ghost sellers, scams, unanswered messages
- **Success criterion**: Receives a confirmed meeting time with a vetted seller within minutes of expressing intent

### 5.4 Alex — Platform Administrator

- **Role**: BuySellOS internal operator
- **Goals**: Onboard new dealers; monitor system health; manage demo pipeline
- **Pain points**: Visibility into per-region performance; managing role-based access
- **Success criterion**: Can provision a new dealer account and assign a region in under 2 minutes

---

## 6. User Journeys

### 6.1 Customer journey — "I want a Honda Civic"

1. Customer lands on `buysellos.com`
2. Opens the chatbot; types "Looking for a Honda Civic 2015 or newer under $15K in LA"
3. Chatbot extracts structured filters via LLM, queries the live listings database
4. Returns 5 ranked listings with photos, mileage, price, and seller region
5. Customer picks listing #2 by typing "2" or "I want the second one"
6. System enqueues the lead, dispatches an AI voice call to the seller within seconds
7. AI agent introduces itself, asks if the car is available, and proposes a meeting time
8. Outcome (meeting scheduled / didn't pick / busy) is classified by LLM, stored, and surfaced to the customer
9. If meeting scheduled: customer receives confirmation; lead is marked `called`. If not: lead is re-queued with a backoff

### 6.2 Dealer journey — Morning shift

1. Dealer logs in at `buysellos.com/login` (region-scoped, JWT-authenticated session)
2. Dashboard displays: leads scraped overnight, top 4 listings in a rotating carousel, recent AI call activity, conversion KPIs
3. Dealer browses **Leads** view filtered to their region; applies price/mileage filters
4. Opens a lead's detail page; reviews car info, VIN, photos, contact data
5. Clicks **Deploy AI Call** — same pipeline as the customer flow
6. Reviews call results in the **Calls** view with full transcripts and audio recordings
7. For successful calls, dealer follows up to physically inspect the vehicle

### 6.3 Admin journey — Onboarding a new region

1. Admin logs in at `buysellos.com/admin_login`
2. Creates a new dealer user, assigns region (LA, SF, or Sacramento)
3. Sets initial password; user receives credentials out-of-band
4. Admin monitors the demo-request pipeline; updates request status as sales contacts prospects
5. Admin can audit any region's leads, calls, and conversion rates

---

## 7. Functional Requirements

### 7.1 Lead Discovery (Scraper)

| Req ID | Requirement |
|---|---|
| FR-S-01 | System SHALL scrape Craigslist `cars+trucks` listings for Los Angeles, San Francisco, and Sacramento markets |
| FR-S-02 | System SHALL run the scrape on a configurable interval (default: every `SCRAPE_INTERVAL_MINUTES`) |
| FR-S-03 | System SHALL deduplicate listings by VIN where VIN is valid (17 chars, no I/O/Q); else by composite of title + price + image URL + contact + source URL |
| FR-S-04 | System SHALL filter out listings without extractable contact info (phone or email) |
| FR-S-05 | System SHALL enrich each listing via LLM to extract: make, model, year, mileage, VIN, title status, condition, normalized price, normalized state |
| FR-S-06 | System SHALL validate enrichment via a judge LLM and retry below a confidence threshold |
| FR-S-07 | System SHALL generate a 1024-dim embedding per listing via `text-embedding-3-small` for vector search |
| FR-S-08 | System SHALL persist listings to MongoDB with `created_at` timestamp |
| FR-S-09 | System SHALL expose on-demand scrape endpoints with optional filter JSON (for ad-hoc dealer queries) |
| FR-S-10 | System SHALL bypass captchas via proxy rotation and exponential backoff (up to 3 attempts) |

### 7.2 Conversational Search (Chatbot)

| Req ID | Requirement |
|---|---|
| FR-C-01 | System SHALL classify user intent into: greeting, car_search, car_selection, question, off_topic, unclear |
| FR-C-02 | System SHALL extract structured filters from natural language: make/model, year range, price range, mileage range, body type, drive type, fuel type, transmission, color, title status, condition, seller type, postal code |
| FR-C-03 | System SHALL execute extracted filters against the listings database and return up to 5 ranked results |
| FR-C-04 | System SHALL respond in conversational natural language, not as a structured form |
| FR-C-05 | System SHALL stream listing results to the client via Server-Sent Events for progressive rendering |
| FR-C-06 | System SHALL persist full chat history per `user_id` × `session_id` to enable context continuity across sessions |
| FR-C-07 | System SHALL recognize numbered selections ("1", "2"), ordinals ("the first one"), and natural-language picks ("I'll take number 3") |
| FR-C-08 | On selection, system SHALL dispatch the chosen lead to the Calling Agent service |
| FR-C-09 | System SHALL politely decline off-topic requests and redirect to car search |
| FR-C-10 | System SHALL filter to only listings with valid seller phone numbers before presenting |

### 7.3 Outbound Voice (Calling Agent)

| Req ID | Requirement |
|---|---|
| FR-V-01 | System SHALL initiate outbound voice calls via ElevenLabs conversational AI |
| FR-V-02 | System SHALL pass lead-specific context (make, model, year, asking price, region) into the agent's runtime prompt |
| FR-V-03 | System SHALL normalize all phone numbers to E.164 format before dialing (assume US +1 if 10 digits) |
| FR-V-04 | System SHALL poll call status in real time and detect missed calls after 30 seconds of no pickup |
| FR-V-05 | System SHALL capture the full transcript with speaker roles, call duration, and audio reference |
| FR-V-06 | System SHALL classify call outcomes into: Success, Did Not Pick, Unsuccessful – Busy w/ Reschedule, Unsuccessful – Busy w/o Reschedule, Unsuccessful – Other |
| FR-V-07 | System SHALL extract meeting details (time, date, location) from successful calls |
| FR-V-08 | System SHALL re-queue non-success leads with exponential backoff, up to 5 retry attempts, then mark `call_failed` |
| FR-V-09 | System SHALL respect seller-proposed callback times if present in the transcript, defaulting to a 1-hour delay otherwise |
| FR-V-10 | System SHALL run a background polling worker that auto-dials any lead with status `pending_call` whose reschedule time has passed |
| FR-V-11 | System SHALL expose a manual `/call` endpoint for on-demand calls from the dealer dashboard or chatbot |

### 7.4 Dealer Dashboard (Admin Backend + Frontend)

| Req ID | Requirement |
|---|---|
| FR-D-01 | System SHALL authenticate dealers and admins via JWT (HS256) with configurable expiry |
| FR-D-02 | System SHALL scope every dealer's view to their assigned region |
| FR-D-03 | System SHALL provide a dashboard with: today's lead count, total leads, contacts made, deals in progress, conversion rate |
| FR-D-04 | System SHALL display an auto-rotating carousel of top 4 active leads with 5-second intervals |
| FR-D-05 | System SHALL provide grid and list views of all region-scoped leads, with text search and price/mileage filters |
| FR-D-06 | System SHALL provide a lead detail view with full vehicle data, contact info, complete call history, and a Deploy AI Call action |
| FR-D-07 | System SHALL provide a calls view with searchable transcripts, outcome filters, and a full call detail view (transcript, audio reference, meeting details, summary) |
| FR-D-08 | System SHALL allow dealers to favorite leads and mark them contacted |
| FR-D-09 | System SHALL provide a Craigslist repost editor with multi-step wizard for resale workflows |
| FR-D-10 | System SHALL invalidate stale sessions and prompt re-authentication via a session-expired modal |

### 7.5 Auto Parts Search

| Req ID | Requirement |
|---|---|
| FR-P-01 | System SHALL provide a cascading dropdown selector: year → make → model → category → subcategory |
| FR-P-02 | System SHALL search Car-Part.com via browser automation when a query is submitted |
| FR-P-03 | System SHALL maintain a MongoDB-backed catalog cache with 24-hour TTL |
| FR-P-04 | System SHALL allow admins to trigger a background refresh of the parts catalog and view cache age |

### 7.6 Administration

| Req ID | Requirement |
|---|---|
| FR-A-01 | System SHALL auto-create a super-admin from `SUPER_ADMIN_EMAIL` / `SUPER_ADMIN_PASSWORD` on first startup if no admin exists |
| FR-A-02 | System SHALL allow admins to create, list, search, update, activate, deactivate, and delete dealer users |
| FR-A-03 | System SHALL enforce one user per region (configurable constraint) |
| FR-A-04 | System SHALL accept public demo requests via a marketing form and email both the admin and the requester |
| FR-A-05 | System SHALL provide an admin view of all demo requests with status tracking (pending → contacted → completed / cancelled) |
| FR-A-06 | System SHALL allow admins to change their own password |

---

## 8. Non-Functional Requirements

### 8.1 Performance

| ID | Requirement |
|---|---|
| NFR-P-01 | Chatbot search response p95 ≤ 5 seconds end-to-end (including LLM filter extraction + DB query) |
| NFR-P-02 | Dashboard initial page load p95 ≤ 3 seconds on a typical broadband connection |
| NFR-P-03 | AI call dispatch from selection to first ring ≤ 10 seconds |
| NFR-P-04 | Scraper SHALL complete a full 3-region sweep in ≤ 30 minutes |

### 8.2 Reliability & Availability

| ID | Requirement |
|---|---|
| NFR-R-01 | Public site uptime ≥ 99.5% measured monthly |
| NFR-R-02 | All services SHALL run with `restart: unless-stopped` and recover automatically from crashes |
| NFR-R-03 | Failed AI calls SHALL be retried automatically up to 5 times before being marked dead |
| NFR-R-04 | The system SHALL tolerate temporary OpenAI / ElevenLabs / Twilio outages without losing leads |

### 8.3 Security

| ID | Requirement |
|---|---|
| NFR-S-01 | All public traffic SHALL be served over TLS 1.2+ with auto-renewed Let's Encrypt certificates |
| NFR-S-02 | Authentication SHALL use JWT with bcrypt-hashed passwords; tokens SHALL expire per `ACCESS_TOKEN_EXPIRE_MINUTES` |
| NFR-S-03 | Role-based access control SHALL strictly enforce admin-only routes |
| NFR-S-04 | Seller PII SHALL never be exposed in client-side responses to non-authenticated users |
| NFR-S-05 | Container images SHALL be scanned for vulnerabilities on every push to ECR |
| NFR-S-06 | Secrets SHALL live in environment variables only — never in source control |

### 8.4 Scalability

| ID | Requirement |
|---|---|
| NFR-X-01 | The architecture SHALL be horizontally scalable per service (5 independent Docker containers behind a common MongoDB + reverse proxy) |
| NFR-X-02 | The system SHALL support onboarding additional metro regions without code changes — only configuration |
| NFR-X-03 | Lead volume SHALL scale to ≥ 1,000 new listings/day per region without architectural changes |

### 8.5 Compliance & Ethics

| ID | Requirement |
|---|---|
| NFR-C-01 | AI calls SHALL identify themselves as automated agents per US TCPA expectations |
| NFR-C-02 | The system SHALL honor seller do-not-call requests by marking the lead permanently `do_not_call` |
| NFR-C-03 | Call recordings SHALL be retained per applicable state law (single-party consent assumed for LA/SF/Sacramento — CA is two-party; current product disclaim handles this) |

---

## 9. Technical Architecture

```mermaid
flowchart TB
    USER[Customer / Dealer]
    DNS[Route 53<br/>buysellos.com]
    NGINX[Host nginx<br/>TLS termination]

    subgraph EC2[AWS EC2 — Docker Compose]
        FE[react_frontend<br/>nginx + Vite build]
        ADMIN[admin_backend<br/>FastAPI :8001]
        CHAT[car_agent_chatbot<br/>Flask :5001 / SSE]
        CALL[calling_agent<br/>Flask :5002]
        SCRAPE[main_scraper<br/>FastAPI :8000 / Selenium]
    end

    DB[(MongoDB Atlas)]
    OAI[OpenAI<br/>GPT-4.1 + embeddings]
    EL[ElevenLabs<br/>Voice agent]
    TW[Twilio<br/>Telephony]
    CL[Craigslist<br/>LA / SF / Sacramento]

    USER --> DNS --> NGINX --> FE
    FE --> ADMIN
    FE --> CHAT
    CHAT --> CALL
    CHAT --> OAI
    CHAT --> DB
    CALL --> EL --> TW
    CALL --> OAI
    CALL --> DB
    SCRAPE --> CL
    SCRAPE --> OAI
    SCRAPE --> DB
    ADMIN --> DB
```

### 9.1 Service inventory

| Service | Stack | Port | Responsibility |
|---|---|---|---|
| `react_frontend` | React 19, Vite 7, Tailwind 4, React Router 7, nginx | 80 (internal) | SPA for landing, chat, dashboard, admin |
| `admin_backend` | FastAPI, PyJWT, bcrypt, PyMongo | 8001 | Auth, users, leads, calls, parts, demo |
| `car_agent_chatbot` | Flask, OpenAI SDK, PyMongo | 5001 | Intent classification, NL filter extraction, SSE streaming, session persistence |
| `calling_agent` | Flask, ElevenLabs SDK, Twilio, OpenAI | 5002 | Outbound calls, transcript capture, outcome classification, retry orchestration |
| `main_scraper` | FastAPI, Selenium, BeautifulSoup, OpenAI | 8000 | Craigslist scrape, LLM enrichment, embedding generation, scheduled background polling |

### 9.2 Deployment

GitHub Actions builds five Docker images per push to `master`, pushes them to AWS ECR (with `:latest` and `:commit-<sha>` tags, governed by a "keep last 10" lifecycle policy), SSHes into the production EC2 host, pulls the new images, and runs `docker compose up -d`. TLS terminated at host-level nginx with Let's Encrypt; certbot auto-renews. See [deployment_guide.md](deployment_guide.md).

---

## 10. Data Model

| Collection | Purpose | Key fields |
|---|---|---|
| `listings` | Scraped vehicle inventory | `title`, `price`, `make`, `model_name`, `model_year`, `odometer_miles`, `vin`, `State`, `contact_info{phone,email}`, `image_url`, `source_url`, `embedding`, `created_at` |
| `car_appointments` | Leads queued for outbound calls | `_id`, `status` ∈ {pending_call, called, call_failed, no_phone_found}, `call_attempts`, `reschedule_time`, `notification_sent`, `deployed_by` |
| `calls` | Call records & transcripts | `conversation_id`, `lead_id`, `transcript[]`, `call_status`, `call_duration_secs`, `call_label`, `meeting_time`, `meeting_date`, `meeting_location`, `transcript_summary` |
| `users` | Dealer accounts | `email`, `full_name`, `password` (bcrypt), `region`, `role`, `status`, `last_login` |
| `admins` | Admin accounts | `email`, `full_name`, `password` (bcrypt), `role: admin`, `last_login` |
| `chat_sessions` | Conversational state | `session_id`, `user_id`, `messages[]`, `last_updated` |
| `messages` | Individual chat messages | `session_id`, `user_id`, `role`, `content`, `metadata`, `is_final`, `timestamp` |
| `search_status`, `search_results` | Background SSE search state | per-session progress + incremental result documents |
| `demo_requests` | Marketing inbound | `full_name`, `email`, `company`, `message`, `status` |
| `car_parts_catalog` | Cached Car-Part.com taxonomy | `year`, `makes[]`, `models_by_make`, `categories[]`, `scraped_at` |

---

## 11. Third-Party Integrations

| Provider | Purpose | Failure mode |
|---|---|---|
| **OpenAI** | LLM enrichment, intent classification, filter extraction, outcome classification, embeddings | Service degrades to last-known cached results; chat returns clarification prompt |
| **ElevenLabs** | Conversational voice agent | Calls fail soft; leads are re-queued |
| **Twilio** | Telephony (numbers, SIP) | Calls fail soft; leads are re-queued |
| **MongoDB Atlas** | Primary datastore | Hard dependency; service unavailable if Atlas is down |
| **Craigslist** | Lead source | Soft dependency; scraper retries with backoff; existing inventory remains queryable |
| **Car-Part.com** | Parts taxonomy & search | Cached 24h; falls back to stale cache on outage |
| **AWS** (EC2, ECR, Route 53, Elastic IP) | Hosting, image registry, DNS | Infrastructure-level — see [deployment_guide.md](deployment_guide.md) |
| **Let's Encrypt** | TLS certificates | Renewal failures alert via certbot; cert valid for 90 days |
| **Gmail SMTP** | Transactional email (demo requests) | Soft; email failures logged, not blocking |

---

## 12. Assumptions

- All target sellers are US-based with phone numbers in NANP format
- Craigslist remains accessible without legal challenge from CL itself
- ElevenLabs and Twilio US-1 quotas are sufficient for expected call volume
- MongoDB Atlas tier scales with usage; index strategy is sufficient for current lead volumes
- LA, SF, Sacramento markets are CA (single-state regulatory environment for v1)

---

## 13. Out of Scope (v1)

The following are explicitly **not** in current scope:

- Facebook Marketplace or Offerup scraping (Craigslist only for v1)
- Markets outside California (LA / SF / Sacramento only)
- Mobile native apps (responsive web only)
- Payment processing or financing (introductions only — no transactions on platform)
- Automated test drives or DMV/title transfer
- Inbound seller calls (outbound only)
- SMS or WhatsApp outreach channels
- Buyer-side financing pre-qualification
- Multi-language support (English only)

---

## 14. Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Craigslist blocks the scraper IP | High | High | Proxy rotation, exponential backoff, alternate user agents; long-term: diversify sources |
| ElevenLabs voice quality degrades or API changes | Medium | High | Abstract voice provider behind `CallManager`; ability to swap to alternate provider |
| TCPA / state telecom regulations tighten | Medium | High | Built-in do-not-call list; AI self-identification; legal review per market expansion |
| LLM hallucinated contact info or filters | Medium | Medium | Judge LLM validation; phone number sanity checks; strict regex normalization |
| MongoDB Atlas cost growth with embedding storage | Medium | Low | Periodic embedding pruning for stale leads; consider vector-specific store at scale |
| Single EC2 host failure | Low | High | Documented redeploy runbook in [deployment_guide.md](deployment_guide.md); future: HA via ASG + ALB |

---

## 15. Glossary

| Term | Definition |
|---|---|
| **Lead** | A scraped vehicle listing with extractable seller contact info |
| **Listing** | The raw scraped vehicle record from Craigslist |
| **Appointment** | A lead that has entered the call queue |
| **Call outcome label** | One of: Success, Did Not Pick, Busy w/ Reschedule, Busy w/o Reschedule, Other |
| **Region** | A scraped metro area; v1 supports LA, SF, Sacramento |
| **Session** | A persistent chatbot conversation tied to `(user_id, session_id)` |
| **Re-queue** | Resetting a lead's status back to `pending_call` with a future `reschedule_time` |

---

**Document control**: This PRD is maintained as `docs/PRD.md` in the BuySellOS repository ([github.com/ZainUlWahab/CarDealership](https://github.com/ZainUlWahab/CarDealership)). Updates require pull request review by Engineering and Product. Material scope changes (new market, new channel, new entity) require executive sign-off.