# Outreach Pipeline

A Python-based B2B outreach automation tool that finds lookalike companies, discovers decision makers, enriches their contact info, and sends personalized outreach emails — all from a single command.

## How It Works

The pipeline runs in 4 stages:

```
Seed Domain (e.g. stripe.com)
        │
        ▼
┌──────────────────────────────┐
│  Stage 1: CompanyEnrich      │
│  Find similar/lookalike      │
│  companies                   │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│  Stage 2: Prospeo Search     │
│  Find decision makers at     │
│  each company                │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│  Stage 3: Prospeo Enrich     │
│  Get verified work emails    │
│  for each contact            │
└──────────────┬───────────────┘
               │
               ▼
┌──────────────────────────────┐
│  Stage 4: Brevo              │
│  Upload contacts to CRM &   │
│  send personalized emails    │
└──────────────────────────────┘
```

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/AchalRaj0709/outreach-pipeline.git
cd outreach-pipeline
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root with your API keys:

```env
COMPANYENRICH_API_KEY=your_companyenrich_api_key
PROSPEO_API_KEY=your_prospeo_api_key
BREVO_API_KEY=your_brevo_api_key
SENDER_NAME=Your Name
SENDER_EMAIL=you@example.com
```

> **Note:** The `.env` file is listed in `.gitignore` and will not be pushed to GitHub.

## Usage

### Basic run

```bash
python main.py --seed stripe.com
```

### With options

```bash
python main.py --seed stripe.com --limit 5 --list "My Outreach List"
```

| Flag      | Description                              | Default                    |
|-----------|------------------------------------------|----------------------------|
| `--seed`  | Seed company domain to find lookalikes   | `stripe.com`               |
| `--limit` | Max number of lookalike companies        | `3`                        |
| `--list`  | Brevo contact list name                  | `Outreach Pipeline Leads`  |

### Safety check

Before any emails are sent, the pipeline displays a list of all recipients and asks for manual confirmation:

```
============================================================
⚠️  SAFETY CHECK — About to send emails to 4 contacts:
============================================================
   - john@acme.com | John Smith | Acme Corp
   - jane@globex.io | Jane Doe | Globex Inc
============================================================

Proceed and send emails? [y/N]:
```

## Project Structure

```
outreach-pipeline/
├── main.py                  # CLI entry point & pipeline orchestrator
├── stages/
│   ├── __init__.py          # Makes stages/ a Python package
│   ├── companyenrich.py     # Stage 1 — find lookalike companies
│   ├── prospeo.py           # Stage 2 & 3 — find people + enrich emails
│   ├── brevo.py             # Stage 4 — CRM upload + email sending
│   └── utils.py             # Shared HTTP retry logic
├── requirements.txt
├── .env                     # API keys (not tracked by git)
└── .gitignore
```

## API Services Used

| Service                                              | Purpose                        | Auth Method    |
|------------------------------------------------------|--------------------------------|----------------|
| [CompanyEnrich](https://companyenrich.com)            | Find similar companies         | Bearer token   |
| [Prospeo](https://prospeo.io)                         | People search + email enrich   | API key header |
| [Brevo](https://brevo.com)                            | CRM contacts + transactional email | API key header |

## Rate Limits

The pipeline automatically handles rate limiting:

- **Prospeo free plan:** 50 enrichments/day, 20/minute — the script pauses between batches
- **Brevo:** Automatic retry on 429 responses with exponential backoff
- **All APIs:** Retries on 5xx server errors and connection timeouts (via `utils.py`)

## License

This project is for personal/educational use.
