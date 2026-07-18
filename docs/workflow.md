# BuySellOS — How the Product Works

A plain-English overview of how BuySellOS finds cars, talks to sellers, and helps our dealers close deals — written so anyone can understand it.

---

## What BuySellOS does, in one sentence

**It finds used cars for sale online, lets our AI call the sellers, and books meetings for our dealers — automatically.**

---

## The three people who use it

```mermaid
flowchart LR
    C[🧑 Customer<br/>looking to buy a car]
    D[👔 Dealer / Staff<br/>our internal team]
    A[👑 Admin<br/>manages accounts]

    style C fill:#e1f5ff
    style D fill:#fff3cd
    style A fill:#f8d7da
```

| Role | What they see |
|---|---|
| **Customer** | A friendly chatbot at **buysellos.com** |
| **Dealer / Staff** | A full dashboard to manage leads, calls, and listings |
| **Admin** | A control panel to manage who has access |

---

## The Customer journey

```mermaid
flowchart LR
    A[🌐 Visits<br/>buysellos.com] --> B[💬 Chats with AI<br/>I want a Honda Civic<br/>under 15k]
    B --> C[🚗 Sees matching<br/>car listings]
    C --> D[👉 Picks one]
    D --> E[📞 Our AI calls<br/>the seller]
    E --> F[📅 Meeting<br/>scheduled]

    style A fill:#e1f5ff
    style F fill:#d4edda
```

The customer never makes a phone call. The AI does it for them.

---

## The Dealer / Staff journey

```mermaid
flowchart LR
    A[🔐 Logs in] --> B[📊 Dashboard<br/>see today's leads]
    B --> C[📋 Browse Leads<br/>filter by price/year/location]
    C --> D[🔍 Open a lead<br/>see car details]
    D --> E{What to do?}
    E --> F[📞 Deploy AI call<br/>to the seller]
    E --> G[📤 Post to<br/>Craigslist]
    E --> H[🔧 Search for<br/>parts]
    F --> I[📝 Review call<br/>transcripts & recordings]

    style A fill:#fff3cd
    style I fill:#d4edda
```

Every action the dealer takes is logged. Every AI call has a full transcript and audio recording they can listen back to.

---

## Where the cars come from

```mermaid
flowchart LR
    CL[🌐 Craigslist<br/>Los Angeles, San Francisco, Sacramento]
    SC[🔍 Our Scraper<br/>runs every few hours]
    AI[🧠 AI cleans up<br/>the data]
    DB[(🗄️ Our Database)]
    APP[💻 BuySellOS<br/>app]

    CL --> SC --> AI --> DB --> APP

    style CL fill:#e1f5ff
    style APP fill:#d4edda
```

Without our system, a dealer would spend hours every day scrolling Craigslist. We automate that completely.

---

## The five pieces working together

Behind the scenes, BuySellOS is five mini-products that work as one:

| Piece | What it does | Who notices it |
|---|---|---|
| 🎨 **Frontend** | The website itself — what everyone clicks on | Everyone |
| 💬 **Chatbot** | Talks to customers in plain English, finds matching cars | Customers |
| 🔍 **Scraper** | Hunts Craigslist for new car listings around the clock | No one — it just works |
| 📞 **Calling Agent** | The AI voice that phones sellers and books meetings | Sellers (on the phone) |
| ⚙️ **Admin Backend** | Handles logins, leads, calls, user accounts | Dealers + admins |

---

## What makes this special

- 🤖 **The AI calls real people.** Not a chatbot, an actual voice on the phone — powered by ElevenLabs.
- 🌎 **Three cities, automated.** LA, San Francisco, and Sacramento markets, scraped continuously.
- 📞 **Every call is recorded and transcribed** — so dealers can verify outcomes and improve the AI over time.
- 🧠 **Natural-language search.** Customers don't fill out forms — they just say what they want.
- 🔁 **Auto-retry logic.** If a seller doesn't pick up, the AI reschedules and tries again later.

---

## A typical day in numbers

| Activity | Where it happens |
|---|---|
| Customer asks the chatbot for a car | Frontend → Chatbot |
| Chatbot returns 5 matching listings | Database → Chatbot |
| Customer picks one | Frontend |
| AI dials the seller within seconds | Calling Agent |
| Call ends, transcript saved | Calling Agent → Database |
| Dealer reviews call & confirms meeting | Frontend → Admin Backend |

End-to-end, this can happen in **under 5 minutes**.

---

## What's next

For how this product gets built and deployed to the web, see [deployment_guide.md](deployment_guide.md).
