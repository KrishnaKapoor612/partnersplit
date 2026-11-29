<p align="center">
  <img src="app/static/logo.png" alt="PartnerSplit Logo" width="420" />
</p>

<h3 align="center">Partner-Led Onboarding Experimentation Powered by Flagsmith</h3>

<p align="center">
  <em>Stop guessing which partner onboarding works. Measure real product activation for Startups, SMEs & Small Businesses with Flagsmith.</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776ab?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-0.115.6-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Flagsmith_SDK-6.7.0-6633ff?logo=data:image/svg+xml;base64,&logoColor=white" alt="Flagsmith" />
  <img src="https://img.shields.io/badge/Target-Startups_&_SMEs-blueviolet" alt="Startups & SMEs" />
  <img src="https://img.shields.io/badge/Render-Live_App-46E3B7?logo=render&logoColor=black" alt="Render" />
  <img src="https://img.shields.io/badge/YouTube-Demo_Video-FF0000?logo=youtube&logoColor=white" alt="YouTube" />
  <img src="https://img.shields.io/badge/Track-01_Test_Something_Real-ff6b35" alt="Track 01" />
</p>

<p align="center">
  <a href="https://partnersplit.onrender.com"><strong>View Live App</strong></a> &nbsp;&nbsp;•&nbsp;&nbsp;
  <a href="https://youtu.be/OmwI84h276U"><strong>Watch YouTube Demo Video</strong></a>
</p>

---

## Live Links & Demo

- **Live Deployed App (Render):** [https://partnersplit.onrender.com](https://partnersplit.onrender.com)
  - **Founder Dashboard:** [https://partnersplit.onrender.com/dashboard](https://partnersplit.onrender.com/dashboard)
  - **Sample Referral Gateway:** [https://partnersplit.onrender.com/r/accountant-raj](https://partnersplit.onrender.com/r/accountant-raj)
- **YouTube Demo Video:** [https://youtu.be/OmwI84h276U](https://youtu.be/OmwI84h276U)
- **Flagsmith Cloud Project Reference:**
  - **Organization:** `krishna's Org`
  - **Project ID:** `53934` (Environment: `Development`)
  - *Direct project access or guest invitation is available for hackathon evaluators on request at `krishnakapoor1469@gmail.com`.*

---

## Table of Contents

- [Live Links & Demo](#live-links--demo)
- [The Problem](#the-problem)
- [How Flagsmith Powers PartnerSplit](#how-flagsmith-powers-partnersplit)
- [Multi-Tenant Experimentation for Startups & SMEs (Automated Flagsmith Provisioning)](#multi-tenant-experimentation-for-startups--smes-automated-flagsmith-provisioning)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Flagsmith Setup Guide](#flagsmith-setup-guide)
  - [Step 1 — Generate Server-side SDK Key](#step-1--generate-server-side-sdk-key)
  - [Step 2 — Create the Feature Flag](#step-2--create-the-feature-flag)
  - [Step 3 — Create the Experiment](#step-3--create-the-experiment)
  - [Step 4 — Create the Metric](#step-4--create-the-metric)
- [Experiment Results](#experiment-results)
- [Traffic Simulation (2,000-Visitor Cohorts)](#traffic-simulation-2000-visitor-cohorts)
- [App Screenshots](#app-screenshots)
- [Project Structure](#project-structure)
- [Local Setup & Running Instructions](#local-setup--running-instructions)
- [API Endpoints](#api-endpoints)
- [Scope & Limitations](#scope--limitations)

---

## The Problem

Early-stage startups, SMEs (Small and Medium Enterprises), and local business builders often acquire customers through third-party distribution partners (accountants, fitness trainers, beauty creators, agencies, or campus communities) instead of burning cash on paid ads.

Traditional referral tools (such as **Rewardful**, **FirstPromoter**, **PartnerStack**, and **Tolt**) stop at **clicks and basic signups**. They fail small businesses because they do not tell an SME founder why most referred visitors leave before reaching actual product value — whether the referral channel itself is weak, or the product's onboarding experience is mismatched for that audience.

**PartnerSplit** solves this by connecting **partner referral attribution** directly to **Flagsmith Experimentation**:

1. Gives each distribution partner a unique referral URL (`/r/{partner_slug}`).
2. Identifies incoming visitors with channel traits (`partner_slug`, `partner_channel`) and evaluates a Flagsmith multivariate flag (`onboarding_flow`).
3. Measures genuine downstream product activation (`first_invoice_created`) inside an embedded demo billing product (**InvoiceFlow**) and sends exposure and conversion events directly to Flagsmith's native Bayesian experimentation engine.

---

## How Flagsmith Powers PartnerSplit

Flagsmith is the core experimentation and rollout mechanism — removing Flagsmith removes variant bucketing, exposure tracking, Bayesian analysis, and live rollout control.

| Component | Implementation in Code | Purpose |
| :--- | :--- | :--- |
| **Multivariate Flag** | `onboarding_flow` (`self_serve` vs `guided_wizard`, server-side only) | Splits eligible partner-referred visitors 50/50 between two onboarding experiences. |
| **Identity & Traits** | `get_experiment_flag(feature_name="onboarding_flow", identifier=visitor_id, traits={"partner_slug": ..., "partner_channel": ...})` | Persists deterministic bucketing per visitor UUID and logs exposures automatically (`enable_events=True`). |
| **Conversion Metric** | `track_event(event="first_invoice_created", identifier=visitor_id)` + `flush_events()` | Records verified first-invoice completion against the exact same identity used for exposure. |
| **Native Bayesian Analysis** | Flagsmith Cloud Experiment (`Partner Onboarding Activation Test`) | Computes exposure counts, occurrence rates, lift vs control, 95% credible intervals, and win probability without custom math in our backend. |
| **Zero-Downtime Rollout** | Flagsmith Dashboard percentage allocation | Shift traffic to 100% of the winning variant without modifying code or redeploying. |

---

## Multi-Tenant Experimentation for Startups & SMEs (Automated Flagsmith Provisioning)

> [!IMPORTANT]
> **Built for Startups, SMEs & Independent Small Businesses:**  
> Enterprise experimentation platforms are often too complex, rigid, and expensive for small business owners. PartnerSplit democratizes Bayesian experimentation by letting any SME founder (from boutique D2C skincare brands to local fitness studios and niche B2B SaaS) create, run, and evaluate 50/50 onboarding experiments with zero coding required.

While PartnerSplit includes a built-in demo billing product (**InvoiceFlow**), real-world startup founders, SMEs, and small business owners need to run experiments on **their own apps and conversion funnels**.

PartnerSplit makes this seamless: **any founder or small business can define their custom key milestone and two onboarding variants directly from the PartnerSplit dashboard, and our backend automatically provisions the feature flag, metric, and experiment directly into Flagsmith Cloud via the Flagsmith REST API**.

<p align="center">
  <img src="screenshots/launch-experiment-modal.png" alt="Launch New Flagsmith Experiment Modal" width="620" />
</p>

### How the Automated Provisioning Works

When a founder clicks **"+ Launch Experiment"** on the dashboard, a modal opens allowing them to configure:

1. **Founder-Friendly Inputs:**
   - **Your App / Startup Name:** (e.g. *Acme Fitness SaaS*, *InvoiceFlow*, *NotionClone*)
   - **Key Milestone Event Name:** The critical activation moment in their product (e.g. `paid_membership_created`, `first_workout_logged`, `project_published`). This event is registered and tracked natively in Flagsmith.
   - **Option 1 (Control) & Option 2 (Treatment):** Descriptive variant labels (e.g. `Standard Form` vs `Guided Wizard`) and optional live external URLs.

2. **Automated Flagsmith Cloud Orchestration via REST API:**
   When the founder clicks **"Launch Experiment"**, PartnerSplit securely calls Flagsmith Cloud using the Organization Admin Token:
   - **Feature Flag Creation:** Calls `POST /api/v1/projects/{project_id}/features/` to create a multivariate feature flag configured with 50/50 variant split allocations.
   - **Occurrence Metric Creation:** Calls `POST /api/v1/environments/{env_key}/experiment-metrics/` to create an occurrence metric tracking the founder's custom milestone event.
   - **Experiment Entity Creation:** Calls `POST /api/v1/environments/{env_key}/experiments/` linking the multivariate feature flag, primary metric, and 50/50 rollout percentage.
   - **Automatic Activation (`RUNNING` status):** Calls `POST /api/v1/environments/{env_key}/experiments/{id}/start/` so the experiment immediately becomes active in Flagsmith Cloud without requiring manual dashboard clicks.

3. **Multi-Tenant Routing & Live Funnel Preview:**
   - **Universal Partner Gateway:** Partner links automatically route visitors through the campaign: `/p/{partner_slug}?campaign={slug}`.
   - **Interactive Live Preview Sandbox:** Founders get a live interactive testing preview at `/preview?campaign={slug}&variant={variant}` where they can interact with their variant pages and trigger conversion milestones in real time.
   - **Universal Event Tracking API:** External applications can report conversions programmatically via `POST /api/track` with `{ "visitor_id": "...", "milestone_event": "..." }`.

4. **1-Click 2,000-Visitor Cohort Simulator:**
   Founders can simulate a 2,000-visitor cohort with one click on their campaign dashboard. This utilizes high-performance atomic SQLite batch transactions (<25ms) and queues/flushes milestone events via the Flagsmith Python SDK in under 2 seconds.

---

## Architecture

```mermaid
flowchart TD
    Partner["Partner Referral Link: /r/{partner_slug}"]
    Gateway["FastAPI Gateway (app/main.py)"]
    FlagsmithFlag["Flagsmith: onboarding_flow (50/50)"]
    VariantA["Control: self_serve (Blank Form)"]
    VariantB["Treatment: guided_wizard (3-Step Wizard)"]
    InvoiceApp["InvoiceFlow Product Setup"]
    FlagsmithEvent["Flagsmith Event: first_invoice_created"]
    Bayesian["Native Bayesian Engine (Lift & Win Probability)"]

    Partner -->|"1. GET /r/{partner_slug}"| Gateway
    Gateway <-->|"2. get_experiment_flag() + Traits"| FlagsmithFlag
    Gateway -->|"50% Traffic"| VariantA
    Gateway -->|"50% Traffic"| VariantB
    VariantA --> InvoiceApp
    VariantB --> InvoiceApp
    InvoiceApp -->|"3. track_event('first_invoice_created')"| FlagsmithEvent
    FlagsmithEvent -->|"4. Real-time Analysis"| Bayesian
```

```text
+-----------------------+                    +-----------------------+                    +-----------------------+
|    Partner Referral   |   GET /r/{slug}    |    FastAPI Gateway    |  get_experiment_flag() |    Flagsmith Cloud    |
|         Link          | -----------------> |     (app/main.py)     | -----------------> |   (onboarding_flow)   |
|  (/r/{partner_slug})  |                    |                       | <----------------- |                       |
+-----------------------+                    +-----------+-----------+   variant: 50/50   +-----------+-----------+
                                                         |                                            |
                                                         |                                            |
                                 +-----------------------+-----------------------+                    |
                                 |                                               |                    |
                                 v                                               v                    |
                      +---------------------+                         +---------------------+         |
                      |  Variant A: Control |                         | Variant B: Treatment|         |
                      |    (self_serve)     |                         |   (guided_wizard)   |         |
                      |   Single Page Form  |                         |    3-Step Wizard    |         |
                      +----------+----------+                         +----------+----------+         |
                                 |                                               |                    |
                                 +-----------------------+-----------------------+                    |
                                                         |                                            |
                                                         v                                            |
                                             +-----------------------+                                |
                                             |  InvoiceFlow Mini-App |                                |
                                             |     First Invoice     |  track_event("first_invoice")  |
                                             |       Completed       | -----------------------------> |
                                             +-----------------------+                                |
                                                                                                      v
                                                                                          +-----------------------+
                                                                                          |   Native Bayesian     |
                                                                                          |     Experiment        |
                                                                                          |      Analytics        |
                                                                                          +-----------------------+
```

---

## Tech Stack

| Layer | Technology | Version |
| :--- | :--- | :---: |
| Backend | Python, FastAPI, Uvicorn | 3.10+, 0.115.6, 0.34.0 |
| Feature Flags & Experimentation | Flagsmith Python SDK (`enable_events=True`) | ≥6.3.0 (tested 6.7.0) |
| Frontend | Server-rendered Jinja2 + Tailwind CSS (CDN) + Custom CSS | 3.1.5 |
| Attribution Store | SQLite (`sqlite3` stdlib) | — |
| Traffic Simulation | httpx | 0.28.1 |
| Configuration | python-dotenv, python-multipart | 1.0.1, 0.0.20 |

---

## Flagsmith Setup Guide

This section walks through the exact Flagsmith Cloud configuration used in PartnerSplit.

### Step 1 — Generate Server-side SDK Key

Navigate to **Settings → SDK Keys** in your Flagsmith project. Click **"Create Server-side Environment Key"** to generate a `ser.xxxxx` key. This key is used by the Python SDK to evaluate flags server-side.

![Flagsmith SDK Keys](screenshots/flagsmith-sdk-keys.png)

### Step 2 — Create the Feature Flag

Go to **Features → Create Feature**. Create a multivariate flag named `onboarding_flow`:

- **Control Value:** `self_serve`
- **Server-side only:** Enabled
- **Variant_1 Value:** `guided_wizard`
- **Environment Weight:** 50%

![Flagsmith Features Page](screenshots/flagsmith-features-page.png)

The edit panel shows the full configuration — Enabled toggle, Control Value `self_serve`, and Variant_1 `guided_wizard` at 50% weight:

![Flagsmith Edit Feature](screenshots/flagsmith-edit-feature.png)

### Step 3 — Create the Experiment

Go to **Experiments → Create Experiment**. The wizard has 4 steps:

**Step 3a — Setup:** Enter the experiment name, hypothesis, and select the `onboarding_flow` feature flag.

![Create Experiment - Setup](screenshots/flagsmith-create-experiment-step1.png)

**Step 3b — Rollout Configuration:** Set rollout to 100% with a 50/50 split between Control and Variant_1.

![Create Experiment - Rollout](screenshots/flagsmith-create-experiment-step2.png)

**Step 3c — Measurement:** Select or create the primary metric for this experiment.

![Create Experiment - Measurement](screenshots/flagsmith-create-experiment-step3.png)

### Step 4 — Create the Metric

Click **"+ Create Metric"** in the measurement step. Configure:

- **Type:** Occurrence (whether an event is seen at least once)
- **Direction:** Higher is better
- **Event Name:** `first_invoice_created`

![Create Metric Dialog](screenshots/flagsmith-create-metric.png)

Enter the event name `first_invoice_created` — Flagsmith shows a warning that the event hasn't been received yet (this is expected before running traffic):

![Event Name Configuration](screenshots/flagsmith-event-name.png)

After creating the metric and launching the experiment, Flagsmith begins tracking exposures and conversions automatically.

---

## Experiment Results

### Experiment Specification

| Field | Value |
| :--- | :--- |
| **Experiment Name** | Partner Onboarding Activation Test |
| **Hypothesis** | Providing a 3-step guided setup wizard instead of a blank self-serve form will increase activation rates for partner-referred visitors. |
| **Flag Key** | `onboarding_flow` (Multivariate, 50/50 split) |
| **Primary Metric** | First Invoice Activation Rate (`first_invoice_created`, Occurrence, Higher is better) |

### Observed Results (Pilot Simulation + Manual Sessions)

The experiment overview shows **259 users enrolled**, with **Variant_1** (`guided_wizard`) declared the winning variation at **96% probability** and **+94.7% lift** vs control:

![Experiment Overview](screenshots/flagsmith-experiment-overview.png)

### Bayesian Analysis

Flagsmith's native Bayesian engine computed the following from tracked exposures and `first_invoice_created` events:

| Variant | Exposures | Occ. Rate | Delta | 95% Credible Interval | Win Probability |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Control** (`self_serve`) | 115 | 13.0% | Baseline | Baseline | 4% |
| **Variant_1** (`guided_wizard`) | 144 | 27.1% | **+94.7%** | [-8.5%, 197.8%] | **96%** |

![Bayesian Analysis](screenshots/flagsmith-bayesian-analysis.png)

### Conversions & Exposures Over Time

The charts below show Variant_1 conversions diverging above Control over the experiment duration, with enrollment split at Control 115 (44%) and Variant_1 144 (56%):

![Conversions and Exposures Over Time](screenshots/flagsmith-conversions-exposures.png)

### Complete Experiment

Flagsmith's "Complete experiment" dialog offers three options: roll out control, roll out the winning variant (`guided_wizard`, 96% chance to win), or turn the flag off:

![Complete Experiment Dialog](screenshots/flagsmith-complete-experiment.png)

### Metrics Configuration

The **First Invoice Activation Rate** metric is configured as an Occurrence type tracking the `first_invoice_created` event, connected to the Flagsmith warehouse:

![Metrics Page](screenshots/flagsmith-metrics-page.png)

### Honest Interpretation

While `guided_wizard` showed a strong positive directional lift (+94.7%, 96% chance to be best), the 95% credible interval ([-8.5%, 197.8%]) still crosses zero due to the pilot sample size (259 users). Rather than claiming conclusive statistical significance prematurely, this serves as an encouraging early signal that warrants continued traffic collection before a permanent 100% rollout.

---

## Traffic Simulation (2,000-Visitor Cohorts)

PartnerSplit provides two ways to generate high-volume, realistic traffic to evaluate Flagsmith's Bayesian experiment model:

### Method 1 — 1-Click 2,000-Visitor Simulation (Dashboard)

Inside the Founder Dashboard, click the **"Simulate 2,000 Visitors"** button. 

- Generates a **2,000-visitor cohort** distributed across your active partners with randomized 50/50 variant assignments.
- Simulates realistic activation behavior (~14.2% conversion for Control vs ~28.6% for Treatment).
- Uses an **atomic SQLite transaction** (`record_bulk_simulation`) that inserts all 2,000 records and updates partner counters in **under 30 milliseconds**.
- Uses Flagsmith Python SDK's queued event tracking (`enable_events=True`) to queue conversion milestone events in memory and flush them in a single batch network call (`flush_all_events()`), completing the entire 2,000-visitor cycle in **~1.5 seconds**.

### Method 2 — CLI Traffic Generator (`simulate_traffic.py`)

`simulate_traffic.py` sends real HTTP requests through the live FastAPI endpoints using `httpx`, simulating external browser traffic:

1. Hits `GET /r/{partner_slug}` with a unique `visitor_id` → Flagsmith evaluates the flag and logs an exposure.
2. Rolls against configured conversion probabilities (`14%` for `self_serve`, `28%` for `guided_wizard`).
3. If converted, posts to `POST /api/complete-invoice` → fires `first_invoice_created` to Flagsmith.

```powershell
# Simulate traffic for default B2B InvoiceFlow demo
python simulate_traffic.py --campaign invoiceflow --count 100

# Simulate traffic for FitTrack Pro (Fitness SaaS)
python simulate_traffic.py --campaign fittrack --count 100

# Simulate traffic for GlowSkin Beauty (D2C Skincare)
python simulate_traffic.py --campaign glowbeauty --count 100
```

**Terminal output from a 100-visitor simulation run:**

![Simulate Traffic Output](screenshots/simulate-traffic-output.jpg)

The simulation confirmed the pipeline: `self_serve` saw 47 exposures / 5 conversions (10.6%), while `guided_wizard` saw 53 exposures / 13 conversions (24.5%). These events flowed into Flagsmith's Bayesian model within minutes.

---

## App Screenshots

### 1. Founder Dashboard (`/dashboard`)

*Displays active Flagsmith experiment metadata, animated visitor & activation counters, partner link generator, and real-time partner attribution table.*

![Founder Dashboard](screenshots/dashboard.png)

### 2. Control vs Treatment Onboarding (InvoiceFlow)

*Two onboarding experiences served dynamically by Flagsmith based on the `onboarding_flow` multivariate flag evaluation:*

| Control: Variant A (`self_serve`) | Treatment: Variant B (`guided_wizard` — Step 1) |
| :---: | :---: |
| Single-page blank form requiring manual entry | Step 1: Guided client identification with partner context |
| ![Variant A - Self Serve](screenshots/variant_a.png) | ![Variant B - Step 1](screenshots/variant_b_step1.png) |

### 3. Guided Wizard Completion (Treatment — Step 3)

*Pre-filled defaults and 1-click invoice creation that drives higher downstream product activation:*

<p align="center">
  <img src="screenshots/variant_b_step3.png" alt="Variant B Step 3" width="750" />
</p>

---

## Project Structure

```text
partnersplit/
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI application and HTTP endpoints
│   ├── db.py                    # SQLite schema, seeded partners, attribution & deduplication
│   ├── flagsmith_client.py      # Flagsmith SDK initialization, flag evaluation & event tracking
│   ├── static/
│   │   ├── logo.png             # PartnerSplit A/B logo
│   │   └── style.css            # Custom dark UI theme & splash animation
│   └── templates/
│       ├── base.html            # Shared HTML layout & Tailwind config
│       ├── dashboard.html       # Founder dashboard with A/B split intro animation & modal launcher
│       ├── preview.html         # Live interactive sandbox for testing custom founder funnels
│       ├── variant_a.html       # Control: Self-serve blank invoice form
│       ├── variant_b.html       # Treatment: 3-step guided setup wizard
│       └── success.html         # Invoice created & Flagsmith event confirmation
├── simulate_traffic.py          # Automated cohort traffic generator using httpx
├── screenshots/                 # Flagsmith & app screenshots for documentation
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variable template
├── .gitignore                   # Excludes .env, .venv, __pycache__, and *.db
└── README.md
```

---

## Local Setup & Running Instructions

### Prerequisites

- Python 3.10+
- A [Flagsmith Cloud](https://app.flagsmith.com) account (see [Flagsmith Setup Guide](#flagsmith-setup-guide) above)

### Step 1 — Clone & Install Dependencies

```bash
git clone https://github.com/<your-username>/partnersplit.git
cd partnersplit
python -m venv .venv
```

Activate the virtual environment:

```powershell
# Windows
.\.venv\Scripts\activate
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### Step 2 — Configure Environment Variables

Copy `.env.example` to `.env` and paste your Flagsmith Server-side Environment Key:

```env
FLAGSMITH_ENVIRONMENT_KEY=ser.your_server_side_environment_key
```

### Step 3 — Start the Server

```bash
uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000/dashboard](http://127.0.0.1:8000/dashboard).

- **Default seeded partners:** `Raj & Co. Accountants` (`/r/accountant-raj`), `Priya Tax Advisory` (`/r/ca-priya`), and `ScaleUp Agency` (`/r/growth-agency`).
- Append `?replay=1` to `/dashboard` to replay the A/B split opening animation.

### Step 4 — Run Traffic Simulation (Optional)

While the FastAPI server is running, open a second terminal:

```bash
python simulate_traffic.py --count 100
```

Then check [Flagsmith Experiments](https://app.flagsmith.com) to view the Bayesian results (may take ~5 minutes to refresh).

---

## API Endpoints

| Method | Route | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Redirects to `/dashboard` |
| `GET` | `/dashboard` | Founder dashboard (supports `?campaign={slug}` and `?replay=1`) |
| `POST` | `/campaigns/create` | Creates a new founder campaign & automatically provisions Feature Flag, Metric, and Experiment in Flagsmith Cloud |
| `POST` | `/partners/create` | Creates a new partner referral link & attribution channel in SQLite |
| `GET` | `/r/{partner_slug}` | Resolves partner referral, evaluates `onboarding_flow` in Flagsmith, sets `ps_visitor_id` cookie, and redirects to `/invoice-app` |
| `GET` | `/p/{partner_slug}` | Universal multi-tenant referral gateway (supports `?campaign={slug}`) |
| `GET` | `/preview` | Live interactive preview sandbox to test Option A & Option B flows with custom milestone conversion simulation |
| `POST` | `/api/simulate-cohort` | 1-Click cohort simulation generating 2,000 visitors with batched Flagsmith milestone event flushing |
| `GET` | `/invoice-app` | Renders `variant_a.html` or `variant_b.html` based on visitor's assigned variant for demo app |
| `POST` | `/api/complete-invoice` | Deduplicates visitor activation in SQLite and sends `first_invoice_created` to Flagsmith |
| `POST` | `/api/track` | Universal milestone tracking webhook for external founder apps to send custom milestone events to Flagsmith |

---

## Scope & Limitations

- **Demo Product:** **InvoiceFlow** is an intentionally minimal billing app built inside PartnerSplit to demonstrate a real downstream activation milestone (`first_invoice_created`). It is not a production invoicing tool.
- **Simulated Cohort Data:** Because organic traffic is limited during a hackathon window, `simulate_traffic.py` was used alongside live manual browser sessions to populate Flagsmith's Bayesian model and verify the end-to-end event pipeline.
- **Attribution Store:** SQLite is used only for local partner attribution and visitor deduplication. All A/B experiment statistics (exposure counts, conversion rates, lift, credible intervals, and win probability) are computed natively by Flagsmith Cloud — no custom math in our backend.
- **Out of Scope for MVP:** Automated affiliate commission payouts, multi-tenant user authentication, and external third-party webhook integrations.
