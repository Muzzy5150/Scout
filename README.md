<p align="center">
  <img src="docs/images/scout-logo.png" alt="Scout logo" width="112" />
</p>

<h1 align="center">Scout</h1>

<p align="center">
  <strong>Find it without the hunt.</strong><br />
  An AI marketplace agent that turns natural-language requests into focused second-hand searches, comparable results, and buyer-approved seller outreach.
</p>

<p align="center">
  <img alt="React" src="https://img.shields.io/badge/React-19-20232a?logo=react&logoColor=61dafb" />
  <img alt="Python" src="https://img.shields.io/badge/Python-3.14-3776ab?logo=python&logoColor=white" />
  <img alt="OpenAI" src="https://img.shields.io/badge/OpenAI-powered-111111?logo=openai&logoColor=white" />
  <img alt="MongoDB" src="https://img.shields.io/badge/MongoDB-Atlas-47a248?logo=mongodb&logoColor=white" />
  <img alt="Render" src="https://img.shields.io/badge/Deploy-Render-000000?logo=render&logoColor=white" />
</p>

![Scout landing page](docs/images/scout-home.png)

## What Scout does

Scout is a full-stack marketplace assistant for buyers who know what they want but do not want to sift through endless listings. Describe an item, budget, condition, and location in plain English; Scout extracts useful filters, searches indexed listings, and streams the strongest matches into a focused chat experience.

- Searches in natural language across multiple product categories
- Converts conversational requests into structured listing filters
- Streams matching listings with price, location, source, and direct links
- Remembers search context and numbered selections
- Drafts seller outreach for explicit buyer approval
- Supports Twilio SMS and SendGrid email conversations
- Records seller replies and notifies the buyer
- Includes lead, call, and administrative workflows for expanded deployments

## Product experience

![Scout chat workspace](docs/images/scout-chat.png)

The interface is designed around a simple flow: describe the target, compare a small set of relevant results, review the original listing, and approve contact only when ready. Scout never purchases an item or contacts a seller without buyer action.

## Architecture

```text
React + Vite frontend
        │
        ├── Flask chatbot API ── OpenAI ── MongoDB Atlas
        │        │
        │        ├── Twilio SMS webhooks
        │        └── SendGrid inbound email
        │
        ├── FastAPI listing service + enrichment pipeline
        ├── FastAPI admin API
        └── Optional ElevenLabs/Twilio calling agent
```

| Service | Technology | Role |
|---|---|---|
| [`react_frontend`](react_frontend/) | React, Vite, Tailwind, nginx | Landing page, chat, leads, calls, and admin UI |
| [`car_agent_chatbot`](car_agent_chatbot/) | Flask, OpenAI, PyMongo | Intent parsing, SSE search, sessions, and seller outreach |
| [`main_scraper`](main_scraper/) | FastAPI, Selenium, OpenAI | Listing ingestion, detail extraction, and enrichment |
| [`admin_backend`](admin_backend/) | FastAPI, MongoDB | Authentication, users, leads, and operational APIs |
| [`calling_agent`](calling_agent/) | Flask, ElevenLabs, Twilio | Optional outbound voice workflow and call classification |

## Run locally

### Requirements

- Docker Desktop
- MongoDB Atlas connection string
- OpenAI API key
- Optional Twilio, SendGrid, and ElevenLabs credentials

### Start the platform

```bash
cp .env.example .env
# Add credentials to .env, then:
docker compose up --build
```

Open [http://localhost:5173](http://localhost:5173).

Individual health checks:

```text
Frontend       http://localhost:5173
Listing API    http://localhost:8000/health
Admin API      http://localhost:8001/health
Chatbot API    http://localhost:5001/health
Calling agent  http://localhost:5002/health
```

## Deploy

The repository includes [`render.yaml`](render.yaml), which defines the streamlined Render deployment for the public frontend, chatbot, and listing service.

1. Fork or clone this repository.
2. In Render, create a new Blueprint from the repository.
3. Use the `main` branch and `render.yaml` at the repository root.
4. Supply secrets through Render's environment-variable prompts.
5. Configure the Twilio inbound SMS webhook as:

```text
https://YOUR_PUBLIC_DOMAIN/api/chatbot/webhooks/twilio/sms
```

Never commit `.env` or provider credentials. The repository ignores local environment files by default.

## Responsible marketplace integrations

Use authorized APIs, feeds, or written permission for listing ingestion and automated outreach. Marketplace rules vary, and some sites prohibit automated scraping or unsolicited seller communications. Scout's outreach flow is designed to require buyer approval, but deployment operators remain responsible for source terms, consent, and messaging regulations.

## Project status

Scout is an active prototype. The polished marketplace UI, conversational search, MongoDB persistence, seller outreach workflow, and Render deployment configuration are implemented. Provider-backed live search and communication depend on valid credentials, permissions, and authorized listing sources.

---

<p align="center"><strong>Scout — spend less time searching and more time deciding.</strong></p>
