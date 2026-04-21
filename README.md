# JobFlow — AI Job Search Copilot

One-line description: A local, privacy-first assistant that analyzes job postings against a resume to produce market insights, fit scores, and a focused improvement plan.

## Problem It Solves
Job seekers waste time applying to roles that are a poor fit and struggle to identify which skills will most improve their chances. JobFlow turns a folder of job postings into a clear market snapshot, then compares that market to a resume to highlight gaps and create a practical action plan.

## How It Works (Architecture)
JobFlow runs in three phases, each producing a report you can read or share.

1. **Market Analysis**
   - Extracts structured data from job posting PDFs
   - Aggregates common skills, tools, and responsibilities
   - Outputs a market analysis report

2. **Resume Gap Analysis**
   - Compares a resume against the market analysis
   - Identifies strengths and missing skills
   - Categorizes gaps into quick wins and longer-term goals

3. **Application Advisor**
   - Evaluates a single posting for fit
   - Generates a tailored application report
   - Produces a focused 8-week improvement plan

High-level flow:

```
PDF postings + resume.pdf
           |
           v
    Phase 1: Market Analysis
           |
           v
     Phase 2: Gap Analysis
           |
           v
     Phase 3: Advisor
           |
           v
   Reports (market, gap, app, plan)
```

## Tech Stack
- Python 3.10+
- OpenRouter (LLM inference)
- Tavily (search, optional)
- PyMuPDF (PDF parsing)
- Pydantic (structured data)
- Requests, python-dotenv

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.env`:

```
OPENROUTER_API_KEY=your_key
TAVILY_API_KEY=your_key
```

## Data Setup
- Add job posting PDFs to `data/postings/`
- Add your resume PDF to `data/resume/`

Important: Do not commit your resume or personal files.
This repo ships without sample PDFs or reports.

## Run (CLI)

### Phase 1 — Market Analysis
```bash
python analyze_market.py --verbose
```
Output: `reports/market_analysis.md`

### Phase 2 — Resume Gap Analysis
```bash
python analyze_resume.py --verbose
```
Output: `reports/gap_analysis.md`

### Phase 3 — Application Advisor
```bash
python advise.py data/postings/your_posting.pdf --verbose
```
Outputs:
- `reports/application_report.md`
- `reports/action_plan.md`

## Run (Web)
Start the FastAPI server:

```bash
uvicorn src.web.app:app --reload
```

Then open `http://127.0.0.1:8000` to upload a resume PDF and one or more job posting PDFs.
Uploads are saved under `data/uploads/` in a timestamped folder.

## Example Output (Excerpt)

```
Fit Score: 72%
Recommendation: Apply

Strengths:
- Python + data processing
- ETL pipeline experience

Gaps:
- Airflow or orchestration tooling
- Production monitoring

Next Steps (8-week plan):
- Week 1-2: Build a small ETL pipeline with logging
- Week 3-4: Add scheduling and retries
- Week 5-8: Improve observability and testing
```

## Skills Demonstrated
- PDF ingestion and data extraction
- Structured analysis with Pydantic
- LLM prompt design and evaluation
- Report generation and automation
- Practical product thinking (fit scoring + action plan)

## Notes
- Outputs are deterministic in structure but content may vary slightly due to LLM behavior.
- Designed as a support tool, not a final decision maker.
