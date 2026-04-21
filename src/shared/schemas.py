from pydantic import BaseModel
from typing import Optional, List

class JobPosting(BaseModel):
    job_title: str
    company_name: str
    location: Optional[str] = None
    required_skills: List[str]
    preferred_skills: Optional[List[str]] = None
    experience_level: Optional[str] = None
    education_requirements: Optional[str] = None
    salary_range: Optional[str] = None
    key_responsibilities: List[str]
    company_research: Optional[str] = None

class Resume(BaseModel):
    hard_skills: List[str]
    soft_skills: Optional[List[str]] = None
    work_experience: Optional[List[str]] = None
    education: List[str]
    certifications: Optional[List[str]] = None
    projects: Optional[List[str]] = None
    keywords: Optional[List[str]] = None