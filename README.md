# BuySellOS

A full-stack, multi-service platform that scrapes used-car listings from Craigslist, enriches them with LLMs, exposes them through a chatbot, lets users select a car, and then dispatches an AI voice agent to call the seller and schedule a meeting. An admin dashboard manages users, leads, and parts.

## Architecture

The repo is a polyrepo-in-a-monorepo: five independently deployable services that share a single MongoDB and `.env` file.

```
                ┌────────────────────┐
                │   react_frontend   │  (Vite + React, port 5173)
                └─────────┬──────────┘
                          │ REST / SSE
       ┌──────────────────┼─────────────────────┐
       │                  │                     │
┌──────▼──────┐   ┌───────▼────────┐   ┌────────▼────────┐
│ admin_backend│   │car_agent_chatbot│   │  main_scraper   │
│ FastAPI 8001 │   │  Flask 5001     │   │  FastAPI 8000   │
└──────┬───────┘   └────────┬────────┘   └────────┬────────┘
       │                    │                      │
       │            ┌───────▼────────┐             │
       │            │ calling_agent  │             │
       │            │ Flask 5002     │             │
       │            └────────┬───────┘             │
       │                     │                     │
       └────────────────┬────┴─────────────────────┘
                        │
                  ┌─────▼─────┐
                  │  MongoDB  │
                  └───────────┘
```

| Service | Tech | Port | Purpose |
|---|---|---|---|
| [main_scraper](main_scraper/) | FastAPI + Selenium | 8000 | Scrapes Craigslist, enriches listings with GPT, writes embeddings to MongoDB |
| [admin_backend](admin_backend/) | FastAPI | 8001 | Auth, user/admin management, parts, leads, demo requests |
| [car_agent_chatbot](car_agent_chatbot/) | Flask | 5001 | Conversational car-search API (SSE) used by the frontend |
| [calling_agent](calling_agent/) | Flask + ElevenLabs + Twilio | 5002 | Places outbound AI voice calls to sellers, classifies outcomes |
| [react_frontend](react_frontend/) | React 19 + Vite + Tailwind | 5173 | Customer & admin UI |

External dependencies: **MongoDB Atlas**, **OpenAI**, **ElevenLabs**, **Twilio**, **SMTP (Gmail)**, **Chrome/Chromedriver** (for Selenium).

---

## Quick Start (Docker, recommended)

The fastest way to get everything running.

### 1. Prerequisites
- Docker Desktop
- A MongoDB connection string (Atlas or self-hosted)
- API keys: OpenAI, ElevenLabs, Twilio

### 2. Configure environment
```bash
cp .env.example .env
```
Edit [.env](.env.example) and fill in every value. The same `.env` is shared by all services via `docker-compose.yml`.

### 3. Run all services
```bash
docker compose up --build
```

The compose file ([docker-compose.yml](docker-compose.yml)) builds and starts all five services on a shared `app-network` bridge.

| URL | Service |
|---|---|
| http://localhost:5173 | Frontend |
| http://localhost:8000/docs | Scraper API (Swagger) |
| http://localhost:8001/docs | Admin API (Swagger) |
| http://localhost:5001/health | Chatbot |
| http://localhost:5002/health | Calling agent |

To stop: `docker compose down`.

---

## Local Development (no Docker)

Run any service standalone for faster iteration. All Python services share the same dependency list, so one virtualenv works for all of them.

### One-time setup

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r admin_backend\requirements.txt
cd react_frontend && npm install && cd ..
copy .env.example .env   # then edit values
```

Make sure Chrome and a matching `chromedriver` are on PATH if you plan to run `main_scraper`.

A convenience batch file exists for the most common combo (backend + frontend):
```powershell
scripts\run.bat
```

### Module-by-module run instructions

#### 1. [main_scraper](main_scraper/) — port 8000

Selenium-driven Craigslist scraper. Runs a background scheduler that re-scrapes every `SCRAPE_INTERVAL_MINUTES` and exposes endpoints for on-demand and filter-driven scraping.

```powershell
cd main_scraper
uvicorn main:app --reload --port 8000
```

Key endpoints (see [main_scraper/main.py](main_scraper/main.py)):
- `GET  /scrape_and_enrich/?time_threshold_minutes=60` — run a full LA/SF/Sacramento sweep
- `POST /filter_search_and_scrape/` — apply UI filters via Selenium and return top N listings
- `POST /filter_search_and_scrape_stream/` — same, as SSE stream
- `GET  /docs` — Swagger UI

Set `ENABLE_SCHEDULER=false` in `.env` to disable the background loop while developing.

#### 2. [admin_backend](admin_backend/) — port 8001

FastAPI service handling auth, users, leads, parts, and demo requests. Creates a super-admin on first start (from `SUPER_ADMIN_EMAIL` / `SUPER_ADMIN_PASSWORD` in `.env`).

```powershell
cd admin_backend
uvicorn main:app --reload --port 8001
```

Routers ([admin_backend/main.py](admin_backend/main.py)):
- `routes_auth` — login, JWT issuance
- `routes_users` — user CRUD (admin-only)
- `routes_data` — lead / appointment data
- `routes_parts` — parts catalogue
- `routes_demo` — public demo-request form

Health check: `GET /health` (also pings Mongo).
Swagger: `GET /docs` (disabled when `ENVIRONMENT=production`).

#### 3. [car_agent_chatbot](car_agent_chatbot/) — port 5001

Conversational search API consumed by the frontend chat UI. Uses GPT to extract filters from a natural-language query, queries the `listings` collection directly, streams results over SSE, and dispatches the chosen car to the calling agent.

```powershell
cd car_agent_chatbot
python app.py
```

Key endpoints ([car_agent_chatbot/app.py](car_agent_chatbot/app.py)):
- `POST /message` — JSON request/response
- `GET  /message` — SSE stream (used by `EventSource` in the frontend)
- `GET  /messages?session_id=&user_id=` — load persisted chat history
- `DELETE /session/<session_id>?user_id=` — clear a session
- `POST /seller-outreach/prepare` — draft a seller SMS/email message for buyer approval
- `POST /seller-outreach/<conversation_id>/send` — send an approved seller message through Twilio/SendGrid
- `POST /webhooks/twilio/sms` — receive seller SMS replies and notify the buyer
- `POST /webhooks/sendgrid/inbound` — receive seller email replies and notify the buyer
- `GET  /health`

It writes chat history to `chat_sessions` and `messages`, seller outreach to `seller_conversations`, and on a car selection it can still `POST` to `${CALLING_AGENT_URL}/call`. Seller outreach is approval-gated: drafting does not contact a seller until the buyer explicitly sends the draft.

#### 4. [calling_agent](calling_agent/) — port 5002

Outbound voice agent. On startup it begins a background polling loop that picks up leads with `status=pending_call` from the appointments collection, dials them via ElevenLabs + Twilio, transcribes, classifies the outcome with an LLM, and either marks the lead as contacted or reschedules.

```powershell
cd calling_agent
python app.py
```

Endpoints ([calling_agent/app.py](calling_agent/app.py)):
- `POST /call` — manual call. Body: `{"lead": { ...listing fields with contact_info.phone... }}`. Responds 202 and runs the call in a worker thread.
- `GET  /health`

For real calls, Twilio must be able to reach `SERVER_URL` (use ngrok in dev: `ngrok http 5002` and set `SERVER_URL` accordingly).

#### 5. [react_frontend](react_frontend/) — port 5173

Vite-powered React 19 SPA with Tailwind 4 and React Router 7. Single app that hosts the marketing landing, the chatbot UI, and the admin dashboard.

```powershell
cd react_frontend
npm install
npm run dev          # http://localhost:5173
npm run build        # production bundle into dist/
npm run preview      # preview the built bundle
npm run lint
```

The Docker build serves the production bundle via nginx ([react_frontend/nginx.conf](react_frontend/nginx.conf)) on container port 80, mapped to host 5173.

---

## Environment Variables

All services load `.env` from the repo root. The full reference is in [.env.example](.env.example); the most important ones:

| Variable | Used by | Notes |
|---|---|---|
| `MONGO_URI`, `MONGO_URL`, `MONGO_DB`, `MONGO_DB_NAME` | all | Atlas connection string; both names exist for historical reasons |
| `MONGO_COLLECTION` (`listings`) | scraper, chatbot | Source-of-truth listings |
| `MONGO_DB_CARS_APPOINTMENTS` | chatbot, calling_agent | Leads queued for calling |
| `MONGO_DB_CALLS_COLLECTION` | calling_agent | Call records |
| `OPENAI_API_KEY` | scraper, chatbot, calling_agent | GPT-4.1 + embeddings |
| `ELEVENLABS_API_KEY`, `AGENT_ID`, `AGENT_PHONE_NUMBER_ID` | calling_agent | Voice agent |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER` | calling_agent, chatbot | Telephony and seller SMS outreach/replies |
| `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`, `SENDGRID_INBOUND_DOMAIN` | chatbot | Seller email outreach and inbound reply parsing |
| `BUYER_NOTIFY_EMAIL`, `BUYER_NOTIFY_PHONE` | chatbot | Buyer notifications when sellers reply |
| `SERVER_URL` | calling_agent | Public webhook URL (ngrok in dev) |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_EMAIL`, `SMTP_PASSWORD`, `ABBAS_EMAIL` | admin_backend | Notifications |
| `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` | admin_backend | JWT |
| `SUPER_ADMIN_EMAIL`, `SUPER_ADMIN_PASSWORD` | admin_backend | Seeded on first start |
| `CALLING_AGENT_URL` | chatbot | Internal service URL, e.g. `http://calling_agent:5002` in Docker, `http://localhost:5002` locally |
| `ENABLE_SCHEDULER` | scraper | Set `false` to skip the background scrape loop |
| `USE_CHROME`, `BROWSER_HEADLESS`, `USE_PROXY` | scraper | Selenium tuning |
| `ENVIRONMENT` | admin_backend, scraper | `development` enables `/docs`; `production` disables it |

---

## Typical end-to-end flow

1. An authorized listing source/API/feed writes enriched listings into `listings`.
2. User opens the frontend, signs in (JWT from `admin_backend`), and chats with the bot.
3. `car_agent_chatbot` classifies intent, extracts filters with GPT, queries `listings`, streams results back over SSE.
4. User selects a listing and approves a seller message draft.
5. `car_agent_chatbot` sends the approved SMS/email through Twilio/SendGrid and stores the conversation in `seller_conversations`.
6. Twilio/SendGrid inbound webhooks store seller replies and notify the buyer by SMS/email.
7. Admin watches the whole thing in the dashboard served by `admin_backend` + `react_frontend`.

Do not deploy automated scraping/contact flows against sites that prohibit them. Use authorized APIs/feeds or written permission for the listing source.

---

## Useful commands

```powershell
# Rebuild a single docker service
docker compose up --build admin_backend

# Tail logs
docker compose logs -f calling_agent

# Run only the frontend + admin backend (the scripts\run.bat shortcut)
scripts\run.bat

# Health checks
curl http://localhost:8001/health
curl http://localhost:5001/health
curl http://localhost:5002/health
```

## Troubleshooting

- **Selenium fails in `main_scraper`** — Chrome and chromedriver versions must match; set `BROWSER_HEADLESS=1` for servers.
- **`calling_agent` can't dial** — check `SERVER_URL` is publicly reachable, Twilio number is verified, and `AGENT_PHONE_NUMBER_ID` matches your ElevenLabs phone integration.
- **CORS errors from frontend** — `admin_backend/main.py` whitelists `localhost:5173`, `localhost:5001`, and `buysellos.com`. Add your dev URL there if needed.
- **MongoDB SSL errors** — all services pin `certifi.where()` as the CA bundle; make sure `certifi` is installed in the active venv.
- **Chatbot can't reach calling agent** — verify `CALLING_AGENT_URL` matches your run mode (Docker service name vs `localhost`).
