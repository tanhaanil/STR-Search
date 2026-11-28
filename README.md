# STR Search - Client Deal Recommendations

An acquisitions-rep workspace for showing fewer, better-fit short-term rental properties. Built with Next.js, React, TypeScript, Tailwind CSS, locally adapted shadcn/ui primitives, FastAPI and SQLite. No external API keys required.

## 1. Run the application

The application is deployed on Vercel and accessible through the following link:

**Live Application:** [https://str-search.vercel.app/](https://str-search.vercel.app/)

### Local Execution

Requirements: Python 3.11 and Node.js/npm.

**One-command startup (Windows):**
Run `.\start-windows.cmd` from the project root.

Alternatively, start both services manually in separate terminals.

**Backend:**
```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

**Frontend (new terminal from project root):**
```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/docs

### Automated Testing

From the `backend` directory, after installing dependencies, run:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

**Test Results:** All 28 automated backend tests passed, covering financial calculations, eligibility rules, recommendation ranking, feedback processing and database persistence.
## 2. System architecture and data flow

```mermaid
flowchart LR
    J["Five JSON datasets"] --> S["store.py"]
    S <--> DB[(SQLite: feedback.db)]
    UI["page.tsx / deal-card.tsx"] <--> API["api.ts"]
    API <-->|HTTP / JSON| M["main.py"]
    M <--> E["service.py"]
    M --> S
    S --> E
```

The supplied JSON files contain **15 clients, 45 deals, 14 markets, 69 feedback records and 20 call summaries**. On first start, `main.py` creates the Store and Engine. `store.py` seeds SQLite, preserves original client/deal/market IDs and loads lookup dictionaries; subsequent feedback is written to the database, not the JSON files. The supplied PostgreSQL `seed.sql` is retained for reference. SQLite avoids a separate server for this small dataset; its local file is `backend/feedback.db`.

`page.tsx` uses `api.ts` to call FastAPI. `main.py` handles the four required routes (`GET /clients`, `GET /clients/{id}`, `GET /clients/{id}/recommendations`, `POST /feedback`). It delegates recommendation processing to `service.py`, which coordinates the specialist modules below.

## 3. Recommendation pipeline - Part A and Part B

```mermaid
flowchart TD
    A["service.py: selected client + all deals"] --> B["markets.py: resolve markets and aliases"]
    B --> C["deal_math.py: client-specific financial calculations"]
    C --> D{"rules.py: any hard rule broken?"}
    D -->|Yes| X["Excluded + reasons"]
    D -->|No| F{"Latest non-timing rejection?"}
    F -->|Yes| Y["Passed by client"]
    F -->|No| G["Eligible deals"]
    H["Part B: notes, calls, latest feedback"] --> I["signals.py: extract preferences"]
    I --> R["ranking.py: focus + fit + adjustments"]
    G --> R
    R --> T["Ranked deals + explanations"]
    T --> U["service.py: market suggestions if undecided"]
    U --> V["main.py: JSON response to dashboard"]
    X --> V
    Y --> V
```

### Part A - Recommendation engine

**1. Financial calculations (`deal_math.py`).** When a representative selects a client, `service.py` evaluates all 45 deals using that client's down-payment and co-hosting rates. Cash needed = purchase price × down-payment rate + purchase price × closing-cost rate + setup costs × 1.10. Annual debt service is calculated using a 30-year fixed mortgage on the remaining loan principal. For each supplied low/mid/high revenue estimate, cash flow = revenue − operating expenses − revenue × co-hosting rate − debt service; CoC = cash flow / cash needed × 100%. The results show how much cash the client needs and what annual return they could receive under each scenario.

**2. Hard rules (`rules.py`).** The engine excludes deals if cash needed exceeds the client's budget (up to 10% extra only for flexible clients), the market is avoided, bedrooms are below the minimum, or low-case CoC is below 3%. Lifestyle clients instead require non-negative low-case cash flow. Every broken rule is reported. Previous non-timing rejections are separated from eligible deals.

**3. Ranking calculation (`ranking.py`).** Eligible deals receive a financial focus score (F) using percentiles: cash flow = 70% mid-CoC + 30% low-CoC percentiles; tax savings = year-one tax savings / cash invested; appreciation = expected annual price growth / cash invested; lifestyle = low-case cash flow (each of the latter three converted to a percentile). Personal fit is calculated as 35% setting + 25% market + 20% wow factors + 10% renovation fit + 10% turnkey fit. First-, second- and third-choice settings score 1.0, 0.6 and 0.25. The final score is 0.55 × F + 0.45 × Fit + behavioural adjustment (0.30 × F + 0.70 × Fit + adjustment for lifestyle). The dashboard displays the top five, remaining ranked deals, explanations and exclusions.

### Part B - Client intelligence and market discovery

```mermaid
flowchart LR
    A["deal_math.py: financial results"] --> R["ranking.py"]
    B["Client preferences + property features + market data"] --> R
    C["Notes, calls, feedback"] --> S["signals.py"]
    S -->|"Signals via service.py"| R
    D["rules.py: eligible deals"] --> R
    R --> E["Ranked recommendations"]
    E --> M["service.py: market suggestions"]
```

`signals.py` extracts structured preferences from comments, calls and onboarding notes using predefined text patterns. `service.py` passes these signals to `ranking.py`, where they adjust the financial-focus and personal-fit scores from Part A. For example, a complaint about nearby neighbours produces a privacy signal: matching privacy features receive +0.10, while similarly small lots can receive −0.08. Other adjustments include ski access (+0.12 when matched), newer buildings (+0.08) and previously liked markets (+0.06). Combined adjustments are capped between −0.45 and +0.30; hard rules always take precedence.

**Undecided clients:** `service.py` suggests up to three markets using 45% setting preference, 35% best eligible deal score and 20% normalized appreciation (annual growth divided by 5.5%), with a party-market penalty where applicable.

## 4. Feedback lifecycle

```mermaid
flowchart LR
    A["deal-card.tsx: reaction + comment"] --> B["api.ts: POST /feedback"]
    B --> C["main.py: validate"] --> D["store.py: insert event"] --> E[(SQLite)]
    D --> F["page.tsx: request refresh"] --> G["service.py: read latest feedback"]
    E --> G
    G --> H["signals.py + ranking.py"] --> I["Updated dashboard"]
```

Feedback is saved by `store.py` in SQLite. The frontend requests updated recommendations; `service.py` reads the latest feedback, `signals.py` regenerates preferences and `ranking.py` recalculates scores. A like marks an eligible deal as liked; a dislike normally moves it to Passed, except timing-only objections. The latest reaction determines the current status.

## **5. Research, assumptions and next steps**

Reviewing the assessment, datasets and reference code identified inconsistent market names, missing attributes and duplicate underwritings. These are handled through market normalization, missing-bedroom exclusion and preservation of original IDs. Ranking weights and call-stated cash limits are treated as engineering assumptions.


## 6. Conclusion and Design Justification

A rule-based recommendation engine was chosen instead of an LLM because the dataset is relatively small and client preferences can be extracted using predefined text patterns. This approach provides consistent, transparent and explainable recommendations while avoiding external API dependencies, unpredictable outputs, additional latency and runtime costs. An LLM could be considered in future versions if client feedback becomes more complex and rule-based extraction proves insufficient.

AI tools were used for analysis and development to accelerate the development process.
