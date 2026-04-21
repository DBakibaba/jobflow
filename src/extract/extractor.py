import os
import json
import fitz
from openai import OpenAI
from dotenv import load_dotenv
from src.shared.schemas import JobPosting

load_dotenv()

client=OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)

def extract_text_from_pdf(pdf_path:str)->str:
    doc=fitz.open(pdf_path)
    text=""
    for page in doc:
        text+=page.get_text()
    return text

def extract_job_posting(pdf_path:str)->JobPosting:
    
    text=extract_text_from_pdf(pdf_path)

    prompt=f"""Extract job posting information from the text below.
    
    Return a JSON object with exactly these fields:
    
    {JobPosting.model_json_schema()}
    
    If a field is not found in the posting, set it to null.
    Job posting text:
    {text}
    """

    response=client.chat.completions.create(
        model="google/gemini-2.0-flash-001",
        messages=[{"role": "system", "content": "You are a job posting data extractor. Always respond with valid JSON only."},
            {"role": "user", "content": prompt}
        ],
        response_format={"type": "json_object"}
    )
    
    data = json.loads(response.choices[0].message.content)
    return JobPosting(**data)
    