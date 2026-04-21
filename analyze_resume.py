import os
import json
import sys
from openai import OpenAI
from dotenv import load_dotenv
from src.extract.extractor import extract_text_from_pdf
from src.shared.schemas import Resume

load_dotenv()

client=OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

def log(message:str,verbose:bool):
    if verbose:
        print(f"[DEBUG] {message}", file=sys.stderr)

def extract_resume(pdf_path:str,verbose:bool)->dict:
    log(f"Extracting resume from {pdf_path}", verbose)
    text = extract_text_from_pdf(pdf_path)
    
    response = client.chat.completions.create(
        model="google/gemini-2.0-flash-001",
        messages=[
            {
                "role": "system",
                "content": "You are a resume parser. Always respond with valid JSON only."
            },
            {
                "role": "user",
                "content": f"""Extract resume information from the text below.
Return a JSON object with exactly these fields:
{Resume.model_json_schema()}

Resume text:
{text}"""
            }
        ],
        response_format={"type": "json_object"}
    )
    
    data = json.loads(response.choices[0].message.content)
    resume = Resume(**data)
    return resume.model_dump()


def generate_gap_analysis(resume_data: dict, market_report: str, verbose: bool) -> str:
    log("Generating gap analysis", verbose)
    
    response = client.chat.completions.create(
        model="google/gemini-2.0-flash-001",
        temperature=0.3,  # more consistent output
        messages=[
            {
                "role": "system",
                "content": "You are a strict and analytical career advisor. You only use provided data and give actionable, structured insights."
            },
            {
                "role": "user",
                "content": f"""
Analyze the candidate's resume against the job market analysis and produce a HIGH-QUALITY gap analysis.

---

## RULES
- Only use the provided data (no guessing)
- Be specific and actionable (no generic advice)
- Prioritize gaps based on importance (frequency in market)
- Use clear bullet points (no long paragraphs)

---

## OUTPUT FORMAT (STRICT MARKDOWN)

## Strengths
- List matching skills with reasoning
- Example: "Python appears in many postings and is present in resume"

## Gaps

### 🔹 High Priority
- Missing skills that appear frequently in the market
- Include WHY it matters

### 🔹 Quick Wins (resume fixes)
- Missing keywords or poor wording
- Example: "You have REST API experience but did not list it clearly"

### 🔹 Short-Term (days–weeks)
- Small improvements
- MUST include: what to do + estimated effort

### 🔹 Medium-Term (weeks–months)
- Real skill-building suggestions
- Include project ideas

### 🔹 Long-Term (months+)
- Structural gaps (experience, deep expertise)

---

## Unique Value
- What the candidate has that is rare or valuable
- Explain why it stands out

---

## DATA

Resume Data:
{json.dumps(resume_data, indent=2)}

Market Analysis:
{market_report}

---

Think step-by-step before answering.
Do NOT include your reasoning in the output.
"""
            }
        ]
    )
    
    return response.choices[0].message.content

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Phase 2: Resume Gap Analysis")
    parser.add_argument("--resume", default="data/resume/resume.pdf")
    parser.add_argument("--market", default="reports/market_analysis.md")
    parser.add_argument("--output", default="reports/gap_analysis.md")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    resume_data = extract_resume(args.resume, args.verbose)
    os.makedirs("data/resume", exist_ok=True)
    with open("data/resume/resume.json", "w") as f:
        json.dump(resume_data, f, indent=2)
    log("Resume data saved to data/resume/resume.json", args.verbose)
    
    with open(args.market) as f:
        market_report = f.read()

    log("Comparing resume against market analysis", args.verbose)
    report = generate_gap_analysis(resume_data, market_report, args.verbose)

    with open(args.output, "w") as f:
        f.write(report)

    print(f"Gap analysis saved to {args.output}")

if __name__ == "__main__":
    main()
