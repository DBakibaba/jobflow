import os
import json
import argparse
import sys
from src.extract.extractor import extract_job_posting
from src.shared.tools import search_company
from src.shared.schemas import JobPosting
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

def log(message: str, verbose: bool):
    if verbose:
        print(f"[DEBUG] {message}", file=sys.stderr)
        
def process_posting(pdf_path:str,output_dir:str,verbose:bool)->dict:
    filename=os.path.basename(pdf_path)
    json_filename=filename.replace(".pdf",".json")
    json_path=os.path.join(output_dir,json_filename)

    #if JSON exist ,skip the whole proces
    if os.path.exists(json_path):
        log(f"Skipping {filename}- already processed",verbose)
        with open(json_path) as f:
            return json.load(f)
        
    log(f"Extracting {filename}",verbose)
    posting=extract_job_posting(pdf_path)

    log(f"Searching company:{posting.company_name}",verbose)
    research=search_company(f"{posting.company_name} company culture engineering")
    posting.company_research=research

    data= posting.model_dump()
    with open(json_path,"w") as f:
        json.dump(data,f,indent=2)
    log(f"Saved {json_filename}",verbose)

    return data

def generate_market_report(jobs_data: list[dict], verbose: bool) -> str:
    log(f"Generating market analysis from {len(jobs_data)} postings", verbose)
    
    jobs_json = json.dumps(jobs_data, indent=2)

    response = client.chat.completions.create(
        model="google/gemini-2.0-flash-001",
        temperature=0.3,
        messages=[
            {
                "role": "system",
                "content": "You are a precise and data-driven job market analyst. You extract patterns from structured job data."
            },
            {
                "role": "user",
                "content": f"""
Analyze the job postings and produce a structured MARKET ANALYSIS report.

---

## RULES
- Only use the provided data (no guessing)
- Be specific and actionable (no generic advice)
- Prioritize gaps based on importance (frequency in market)
- Include frequency when possible (e.g., "Python appears in 6/8 postings")
- Justify each high-priority gap (explain WHY it matters)
- Suggest realistic project examples with tech stack for medium-term gaps
- Use clear bullet points (no long paragraphs)

---

## OUTPUT FORMAT (STRICT MARKDOWN)

# Job Market Analysis

## 🔧 Top Skills & Technologies
- List most common skills
- Include frequency (e.g., "Python (6/8 postings)")
- Separate:
  - Required skills
  - Preferred skills

---

## 🎓 Experience & Education
- Typical years of experience required
- Common education requirements
- Any patterns (e.g., degree optional vs required)

---

## 💰 Salary Insights
- List salary ranges if available
- If missing → say "Not consistently listed"
- Show patterns if possible

---

## 🧠 Responsibilities & Role Patterns
- Common responsibilities across postings
- Repeated expectations (e.g., APIs, teamwork, Agile)

---

## 📈 Key Trends (VERY IMPORTANT)
- Identify 3–5 important patterns:
  - Technologies rising in demand
  - Common stack combinations
  - Remote vs onsite trends
  - Junior vs senior expectations

---

## 🎯 Market Priorities
- List top 5 most important skills overall
- These will be used for resume comparison later

---

## DATA

Job Postings:
{jobs_json}

---

Think step-by-step before answering.
Do NOT include reasoning in the output.
"""
            }
        ]
    )

    return response.choices[0].message.content

def main():
    parser = argparse.ArgumentParser(description="Phase 1: Job Market Analysis")
    parser.add_argument("--postings", default="data/postings", help="Folder containing job posting PDFs")
    parser.add_argument("--output", default="data/jobs", help="Folder to save extracted JSON")
    parser.add_argument("--report", default="reports/market_analysis.md", help="Output report path")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")
    args = parser.parse_args()

    os.makedirs(args.output, exist_ok=True)
    os.makedirs("reports", exist_ok=True)

    pdf_files = [
        os.path.join(args.postings, f)
        for f in os.listdir(args.postings)
        if f.endswith(".pdf")
    ]

    log(f"Found {len(pdf_files)} PDF files", args.verbose)

    jobs_data = []
    for pdf in pdf_files:
        data = process_posting(pdf, args.output, args.verbose)
        jobs_data.append(data)

    report = generate_market_report(jobs_data, args.verbose)

    with open(args.report, "w") as f:
        f.write(report)

    print(f"Market analysis saved to {args.report}")

if __name__ == "__main__":
    main()