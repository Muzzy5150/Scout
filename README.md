<div align="center">
  <img src="docs/images/scout-logo.png" alt="Scout" width="104" />

  <h1>Scout</h1>

  <p><strong>The AI agent that hunts the marketplace for you.</strong></p>
  <p>
    Tell Scout what you want. It searches, compares, and helps contact sellers—<br />
    turning hours of marketplace scrolling into one focused conversation.
  </p>

  <p>
    <img alt="Status" src="https://img.shields.io/badge/status-active_prototype-cdff36?style=flat-square&labelColor=11130f&color=cdff36" />
    <img alt="React" src="https://img.shields.io/badge/React-19-11130f?style=flat-square&logo=react&logoColor=cdff36" />
    <img alt="Python" src="https://img.shields.io/badge/Python-3.14-11130f?style=flat-square&logo=python&logoColor=cdff36" />
    <img alt="OpenAI" src="https://img.shields.io/badge/OpenAI-powered-11130f?style=flat-square&logo=openai&logoColor=cdff36" />
    <img alt="MongoDB" src="https://img.shields.io/badge/MongoDB-Atlas-11130f?style=flat-square&logo=mongodb&logoColor=cdff36" />
  </p>
</div>

![Scout marketplace agent](docs/images/scout-home.png)

## Search less. Find better.

Marketplaces are fragmented, noisy, and built for browsing. Scout is built for outcomes. Give it a real request—**“M2 MacBook under $700 near Oakland”**—and it turns that sentence into a structured search, surfaces the strongest matches, and keeps the entire buying workflow in one place.

<table>
  <tr>
    <td width="33%"><strong>01 · Describe it</strong><br /><br />Item, budget, condition, distance, and any deal-breakers—in plain English.</td>
    <td width="33%"><strong>02 · Scout it</strong><br /><br />Scout interprets the request, searches indexed sources, and ranks the most relevant listings.</td>
    <td width="33%"><strong>03 · Make contact</strong><br /><br />Review the listing, approve outreach, and receive seller replies by text or email.</td>
  </tr>
</table>

## One agent. The full hunt.

- **Natural-language search** — turns conversational requests into useful listing filters
- **Focused results** — streams comparable matches with price, location, source, and direct links
- **Persistent context** — remembers the active search and understands numbered selections
- **Buyer-controlled outreach** — drafts and sends seller messages only after explicit approval
- **Reply notifications** — connects Twilio SMS and SendGrid email back to the buyer
- **Operational workspace** — supports saved leads, call workflows, and administrative tooling

<details open>
  <summary><strong>See the Scout workspace</strong></summary>
  <br />

![Scout conversational search workspace](docs/images/scout-chat.png)
</details>

## Built as a real platform

```text
Buyer
  └── React marketplace workspace
        ├── Scout chat API ── OpenAI ── MongoDB Atlas
        │      ├── live search + ranked matches
        │      ├── Twilio SMS conversations
        │      └── SendGrid inbound email
        ├── Listing ingestion + enrichment
        ├── Lead and admin operations
        └── Optional AI calling agent
```

| Layer | Stack | Purpose |
|---|---|---|
| Experience | React 19, Vite, Tailwind | Landing page, conversational search, leads, calls, and admin UI |
| Intelligence | Flask, OpenAI | Intent parsing, search orchestration, sessions, and outreach |
| Data | MongoDB Atlas | Listings, conversations, leads, replies, and user state |
| Listings | FastAPI, Selenium | Ingestion, detail extraction, and enrichment pipeline |
| Communication | Twilio, SendGrid, ElevenLabs | SMS, email, reply alerts, and optional voice workflows |
| Deployment | Docker, Render | Reproducible local and hosted environments |

## Run Scout

### 1. Configure

```bash
cp .env.example .env
```

Add your MongoDB and OpenAI credentials to `.env`. Twilio, SendGrid, and ElevenLabs are optional unless you want messaging or voice workflows.

### 2. Launch

```bash
docker compose up --build
```

Open **[localhost:5173](http://localhost:5173)**. Health endpoints are available on ports `8000` (listings), `8001` (admin), `5001` (chat), and `5002` (calling).

### 3. Deploy

The included [`render.yaml`](render.yaml) provisions the public frontend, chatbot, and listing service as a Render Blueprint. Connect this repository in Render, select `main`, provide the requested environment variables, and deploy.

For inbound Twilio SMS, point the number webhook to:

```text
https://YOUR_PUBLIC_DOMAIN/api/chatbot/webhooks/twilio/sms
```

> [!IMPORTANT]
> Keep provider credentials in environment variables—never commit `.env` files or API keys.

## Repository map

| Directory | Service |
|---|---|
| [`react_frontend/`](react_frontend/) | Product experience and workspace |
| [`car_agent_chatbot/`](car_agent_chatbot/) | AI search, sessions, and seller outreach |
| [`main_scraper/`](main_scraper/) | Listing ingestion and enrichment |
| [`admin_backend/`](admin_backend/) | Users, leads, and operational APIs |
| [`calling_agent/`](calling_agent/) | Optional seller calling workflow |

## Responsible use

Scout is an active prototype. Production deployments should use authorized marketplace APIs, feeds, or written permission and must follow source terms, consent requirements, and messaging regulations. Scout requires buyer approval before seller outreach and does not purchase items on a buyer's behalf.

---

<div align="center">
  <strong>Find it. Compare it. Scout it.</strong>
</div>
