import os
import json
import sys
import argparse
from openai import OpenAI
from dotenv import load_dotenv
from src.extract.extractor import extract_job_posting
from src.shared.tools import search_company

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)


def log(message: str, verbose: bool) -> None:
    if verbose:
        print(f"[DEBUG] {message}", file=sys.stderr)


def safe_read_file(path: str, verbose: bool) -> str:
    if not os.path.exists(path):
        log(f"Missing file: {path}", verbose)
        return ""
    with open(path, "r") as f:
        return f.read()

def safe_load_json(path: str, verbose: bool) -> dict:
    text = safe_read_file(path, verbose)
    if not text:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        log(f"Invalid JSON in {path}: {e}", verbose)
        return {}


def get_company_info(company_name: str, verbose: bool) -> str:
    if not company_name:
        return ""
    try:
        log(f"Searching company: {company_name}", verbose)
        return search_company(f"{company_name} company culture engineering")
    except Exception as e:
        log(f"Company search failed: {e}", verbose)
        return ""


def generate_application_report(job_data: dict, company_info: str, market_report: str, gap_report: str, verbose: bool) -> str:
    log("Generating application report", verbose)

    prompt = f"""
You are a strict and practical job application advisor. Use ONLY the provided data. Do not guess.

OUTPUT FORMAT (STRICT MARKDOWN)
Return exactly these 4 sections, in this order, with these headings and bullet points:

## Fit Assessment
- Fit Score: <0–100%>
- Recommendation: <Apply / Consider / Do Not Apply>
- Evidence: <2–4 bullets citing specific data points>
- Rule: if Fit Score >= 50%, Recommendation must be "Apply".

## Resume Adaptation
- 5–8 bullets with concrete, data-backed edits (keywords, skills, phrasing, ordering).

## Cover Letter Guidance
- 4–6 bullets with specific angles, evidence, and company/context tie-ins.

## Interview Prep
- 5–8 bullets of likely topics and prep actions grounded in the posting and analyses.

STYLE RULES
- Be specific and actionable; avoid generic advice.
- Cite exact skills, responsibilities, or gaps from the provided data.
- No extra sections, no preamble, no closing.
- If the role is outside the candidate's domain (e.g., embedded systems vs data engineering), the fit score must be below 30%
- If required experience is significantly higher (e.g., 5+ years), reduce the score accordingly
DATA

Job Posting (structured JSON):
{json.dumps(job_data, indent=2)}

Company Info (web search):
{company_info}

Market Analysis:
{market_report}

Gap Analysis:
{gap_report}

Think step-by-step before answering.
Do NOT include your reasoning in the output.
"""

    response = client.chat.completions.create(
        model="google/gemini-2.0-flash-001",
        temperature=0.3,
        messages=[
            {"role": "system", "content": "You are a strict and practical job application advisor."},
            {"role": "user", "content": prompt},
        ],
    )

    return response.choices[0].message.content


def generate_action_plan(gap_analysis: str, resume_data: dict, verbose: bool) -> str:
    log("Generating action plan", verbose)

    system_prompt = f"""You are a practical and strict career coach for a junior developer.

Your goal is to create a focused 8-week improvement plan based on the candidate’s gap analysis.

---

## IMPORTANT RULES

- Candidate is a new graduate (0–1 years experience)
- Limit workload to 10-15 hours per week
- Focus ONLY on top 2–3 skills (do NOT include everything)
- Prioritize skills that appear most frequently in the job market
- Certifications are preferred over long courses when time is limited
- Do NOT introduce more than 2 new technologies
- Each week must include at least one hands-on task (not just studying)
- Do NOT suggest learning resources or links
- Give clear time limits (e.g., "do not spend more than 2–3 weeks on this")
- Avoid overwhelming the candidate
- Be strict about what NOT to focus on

### Focus Rules
- Prefer improving one strong project over multiple certifications
- Do NOT introduce tools that do not add clear value
- Focus on outcomes (deployable system, interview readiness)

---

## OUTPUT FORMAT (STRICT MARKDOWN)

# 8-Week Focus Plan

## 🎯 Main Focus (Top 2–3 Skills Only)
- List ONLY the most important skills to improve
- Briefly explain why they matter (based on market demand)

---

## 📅 Weekly Plan

Week 1:
- Task 1
- Task 2

Week 2:
- Task 1
- Task 2

Week 3:
...

Week 8:
...

---

## ⛔ What NOT to Focus On
- List skills or topics to ignore or postpone
- Keep it realistic and protective of time

---

## 🎯 Expected Outcome After 8 Weeks
- What the candidate should realistically be able to do
- What type of roles they can apply for

---

## 🎤 Interview Preparation Focus
- Focus on sharpening existing skills, not learning new ones
- Include 5–7 specific practice tasks
- Example style:
  - "Write a Python function from memory"
  - "Write SQL JOIN and GROUP BY queries without help"
  - "Explain one project clearly in 2 minutes"

---

## DATA

Gap Analysis:
{gap_analysis}

Resume Data:
{json.dumps(resume_data, indent=2)}

---

Think step-by-step before answering.
Do NOT include reasoning in output.
Be specific, realistic, and actionable."""

    response = client.chat.completions.create(
        model="google/gemini-2.0-flash-001",
        temperature=0.3,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": "Generate the plan."},
        ],
    )

    return response.choices[0].message.content


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 3: Application Advisor")
    parser.add_argument("pdf", help="Path to job posting PDF")
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging")
    args = parser.parse_args()

    if not os.path.exists(args.pdf):
        print(f"Error: PDF not found: {args.pdf}", file=sys.stderr)
        return 1

    os.makedirs("reports", exist_ok=True)
    job_name = os.path.basename(args.pdf).replace(".pdf", "")

    log(f"Extracting job posting from {args.pdf}", args.verbose)
    posting = extract_job_posting(args.pdf)

    company_info = get_company_info(posting.company_name, args.verbose)
    posting.company_research = company_info

    market_report = safe_read_file("reports/market_analysis.md", args.verbose)
    gap_report = safe_read_file("reports/gap_analysis.md", args.verbose)
    resume_data = safe_load_json("data/resume/resume.json", args.verbose)

    report = generate_application_report(
        job_data=posting.model_dump(),
        company_info=company_info,
        market_report=market_report,
        gap_report=gap_report,
        verbose=args.verbose,
    )

    output_path = f"reports/application_report_{job_name}.md"
    with open(output_path, "w") as f:
        f.write(report)

    print(f"Application report saved to {output_path}")

    action_plan = generate_action_plan(
        gap_analysis=gap_report,
        resume_data=resume_data,
        verbose=args.verbose,
    )

    action_plan_path = f"reports/action_plan_{job_name}.md"
    with open(action_plan_path, "w") as f:
        f.write(action_plan)

    print(f"Action plan saved to {action_plan_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
