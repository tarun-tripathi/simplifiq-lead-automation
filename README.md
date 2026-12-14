# SimplifIQ Lead Automation

An end-to-end lead pipeline, built as a technical assessment for SimplifIQ. A prospect fills out a form, the system scrapes their website, generates a personalised business audit using Google Gemini, converts it to a PDF, and emails it — all without manual intervention.

---

## What it does

1. **Lead form** — a clean web form collects company details and the prospect's primary business challenge.
2. **Website scraping** — the system fetches the company's homepage, about page, and services page to extract technologies, social links, founding year, and content.
3. **AI report generation** — Gemini 2.5 Flash analyses the scraped data alongside the form submission and produces a structured business audit: executive summary, company overview, industry context, pain points, five prioritised recommendations, quick wins, and next steps.
4. **PDF generation** — the audit is rendered through a Jinja2 HTML template and converted to a multi-page PDF via WeasyPrint.
5. **Email delivery** — the PDF is attached to a branded HTML email and sent to the prospect via Gmail SMTP.
6. **Google Sheets logging** (optional) — each lead is logged with submission timestamp and report status.
7. **Google Drive archiving** (optional) — the generated PDF is uploaded to a designated Drive folder.

## Architecture

**Process flow**

```mermaid
flowchart TD
    A[Lead form submission] --> B[Form validation\nPydantic models]
    B --> C{Website URL\nprovided?}
    C -- Yes --> D[Website scraper\nHomepage / About / Services]
    C -- No --> E[Skip scraping\nUse form data only]
    D --> F[Extract metadata\ntech stack, social links, content]
    E --> F
    F --> G[Gemini 2.5 Flash\nStructured JSON prompt]
    G --> H[Parse AI response\nExecutive summary, pain points,\nrecommendations, quick wins]
    H --> I[Jinja2 template rendering\nreport.html]
    I --> J[WeasyPrint\nHTML to PDF]
    J --> K[Gmail SMTP\nPDF attachment]
    K --> L[Email delivered\nto prospect]
    J --> M[(Google Drive\narchive)]
    B --> N[(Google Sheets\nlead log)]
    K --> N

    style A fill:#1a1a2e,color:#fff
    style L fill:#1a2f1a,color:#6fcf6f
    style G fill:#2a1a3e,color:#c0b4f4
```

**Module pipeline**

```mermaid
flowchart LR
    subgraph Input
        F[form.html\nFastAPI GET /]
        S[POST /submit\nLeadSubmission model]
    end

    subgraph Enrichment
        SC[scraper.py\nrequests + BeautifulSoup4]
        EN[enricher.py\ngoogle-genai SDK]
    end

    subgraph Generation
        PG[pdf_generator.py\nJinja2 + WeasyPrint]
        ES[email_service.py\nsmtplib SMTP]
    end

    subgraph Optional
        SH[sheets_service.py\ngspread]
        DR[drive_service.py\ngoogle-api-python-client]
    end

    F --> S
    S -->|BackgroundTask| SC
    SC -->|ScrapedData| EN
    EN -->|EnrichedCompanyData| PG
    PG -->|PDF path| ES
    PG --> DR
    S --> SH
    ES -->|Report| Prospect([Prospect inbox])

    style Prospect fill:#1a2f1a,color:#6fcf6f
```


---

## Tech stack

- **FastAPI** — web framework and background task handling
- **Google Gemini 2.5 Flash** (`google-genai`) — AI report generation
- **BeautifulSoup4 + requests** — company website scraping
- **Jinja2 + WeasyPrint** — HTML-to-PDF report rendering
- **smtplib** — Gmail SMTP with retry logic
- **gspread + google-api-python-client** — Sheets and Drive integrations (optional)
- **Pydantic** — data validation throughout the pipeline

---

## Project structure

```
simplifiq-lead-automation/
├── app/
│   ├── main.py                  # FastAPI routes
│   ├── config.py                # Environment settings
│   ├── models.py                # Pydantic data models
│   ├── pipeline.py              # Pipeline orchestrator
│   ├── enrichment/
│   │   ├── scraper.py           # Website scraper
│   │   └── enricher.py          # Gemini integration
│   ├── services/
│   │   ├── pdf_generator.py     # PDF rendering
│   │   ├── email_service.py     # SMTP email
│   │   ├── sheets_service.py    # Google Sheets logging
│   │   └── drive_service.py     # Google Drive archiving
│   └── templates/
│       ├── form.html            # Lead intake form
│       └── report.html          # PDF report template
├── reports/                     # Generated PDFs (gitignored)
├── run.py                       # Server entry point
├── requirements.txt
├── .env.example                 # Environment variable reference
└── .gitignore
```

---

## Setup

### 1. Clone and install

```bash
git clone https://github.com/tarun-tripathi/simplifiq-lead-automation.git
cd simplifiq-lead-automation

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

WeasyPrint requires system dependencies on some platforms:

```bash
# macOS
brew install pango

# Ubuntu / Debian
sudo apt install libpango-1.0-0 libpangocairo-1.0-0
```

### 2. Configure environment

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

Open `.env` and set:

```env
GEMINI_API_KEY=your_key_here
SMTP_USER=your_gmail@gmail.com
SMTP_PASSWORD=xxxx xxxx xxxx xxxx
EMAIL_FROM_NAME=SimplifIQ Team
```

**Gemini API key** — free at [aistudio.google.com](https://aistudio.google.com), no billing required.

**Gmail App Password** — your normal Gmail password will not work here. Generate a 16-character App Password at [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords). Paste it exactly as shown — spaces included, no inline comments on the same line.

### 3. Run

```bash
python run.py
```

Open [http://localhost:8000](http://localhost:8000), fill in the form, and check the email inbox.

The server logs each pipeline stage to the terminal. The generated PDF is saved to `reports/`.

---

## Environment variables

| Variable | Required | Description |
|---|---|---|
| `GEMINI_API_KEY` | Yes | Google AI Studio API key |
| `SMTP_USER` | Yes | Gmail address |
| `SMTP_PASSWORD` | Yes | Gmail App Password (16 chars) |
| `EMAIL_FROM_NAME` | No | Sender display name (default: `SimplifIQ Team`) |
| `GOOGLE_SHEETS_ID` | No | Sheet ID for lead logging |
| `GOOGLE_DRIVE_FOLDER_ID` | No | Drive folder ID for PDF archiving |
| `GOOGLE_SERVICE_ACCOUNT_JSON` | No | Service account JSON string (Sheets/Drive) |

The `.env` file is gitignored. Only `.env.example` is committed — it contains no real credentials.

---

## API endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Lead intake form |
| `POST` | `/submit` | JSON payload — triggers pipeline as background task |
| `GET` | `/health` | Health check |

### POST /submit — request body

```json
{
  "full_name": "Jane Smith",
  "email": "jane@company.com",
  "company_name": "Acme Corp",
  "company_website": "acmecorp.com",
  "industry": "Technology",
  "company_size": "11-50",
  "phone": "+1 555 000 0000",
  "primary_challenge": "We spend too much time on manual data entry across three systems that don't talk to each other."
}
```

---

## Notes

- The pipeline runs as a FastAPI `BackgroundTask`, so the form returns a success response immediately. Report delivery typically takes 30–90 seconds.
- If the company website is unreachable, the scraper fails fast and Gemini generates the report using only the form data and industry knowledge.
- Google Sheets and Drive integrations are skipped silently if their environment variables are not set. The core pipeline — scrape, generate, email — works without them.
- The `reports/` directory is gitignored. PDFs are ephemeral server-side files.

---

## Author

Tarun Tripathi — [github.com/tarun-tripathi](https://github.com/tarun-tripathi) — [linkedin.com/in/tarun-tripathi-ml](https://linkedin.com/in/tarun-tripathi-ml)
