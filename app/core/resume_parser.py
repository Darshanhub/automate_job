"""Resume PDF parser using Gemini AI."""
import json
from typing import Dict, Any, Optional
from pathlib import Path
import pdfplumber
from app.core.config import settings
from app.core.logging import get_logger
import google.generativeai as genai

logger = get_logger(__name__)


class ResumeParser:
    """Parse resume PDF and extract structured information using Gemini AI."""
    
    def __init__(self):
        """Initialize Gemini client."""
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model_name = getattr(settings, 'GEMINI_MODEL', 'gemini-2.0-flash-exp')
        self.model = genai.GenerativeModel(model_name)
        logger.info("ResumeParser initialized", model=model_name)
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text content from PDF file.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Extracted text content
        """
        try:
            text_content = []
            
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    text = page.extract_text()
                    if text:
                        text_content.append(text)
            
            full_text = "\n\n".join(text_content)
            logger.info("PDF text extracted", pages=len(text_content), chars=len(full_text))
            
            return full_text
            
        except Exception as e:
            logger.error("Failed to extract PDF text", error=str(e))
            raise ValueError(f"Failed to read PDF: {str(e)}")
    
    async def parse_resume_with_gemini(self, resume_text: str) -> Dict[str, Any]:
        """Parse resume text into structured JSON using Gemini AI.
        
        Args:
            resume_text: Raw text extracted from resume PDF
            
        Returns:
            Structured resume data matching my_resume.json schema
        """
        prompt = f"""
You are a resume parser. Extract information from the following resume text and return ONLY a valid JSON object (no markdown, no code blocks, just raw JSON) matching this exact schema:

{{
  "name": "Full Name",
  "contacts": {{
    "email": "email@example.com",
    "phone": "+1-234-567-8900",
    "location": "City, State",
    "github": "github.com/username (optional)",
    "linkedin": "linkedin.com/in/username (optional)",
    "portfolio": "portfolio-url (optional)"
  }},
  "education": [
    {{
      "school": "University Name",
      "degree": "Degree Name (e.g., BS Computer Science)",
      "grad": "Graduation Year or Expected (e.g., 2026)",
      "gpa": "GPA if mentioned (optional)"
    }}
  ],
  "skills": ["skill1", "skill2", "skill3", ...],
  "projects": [
    {{
      "name": "Project Name",
      "tech": ["technology1", "technology2", ...],
      "bullets": ["achievement or description point 1", "achievement or description point 2", ...]
    }}
  ],
  "experience": [
    {{
      "company": "Company Name",
      "title": "Job Title",
      "dates": "Start - End (e.g., Jun 2023 - Aug 2023)",
      "bullets": ["achievement 1", "achievement 2", ...]
    }}
  ],
  "constraints": {{
    "locations": ["US-remote", "City Name", ...],
    "visa": "Citizenship/Visa Status (e.g., US Citizen, H1B, F1-OPT)",
    "preferred_roles": ["Role 1", "Role 2", ...]
  }}
}}

IMPORTANT RULES:
1. Return ONLY the JSON object - no markdown formatting, no ```json blocks, no explanations
2. If a field is not found in the resume, use empty string "" for strings or empty array [] for arrays
3. Extract ALL skills mentioned (programming languages, frameworks, tools, technologies)
4. For projects, include ALL technical projects with their tech stack and achievements
5. For experience, include internships, jobs, research positions
6. Skills should be comprehensive - include languages, frameworks, databases, tools, cloud platforms, etc.
7. Infer preferred roles from experience/projects if not explicitly stated (e.g., if they have ML projects, add "Machine Learning Intern")
8. For locations, include any mentioned plus "US-remote" if they're in the US
9. The JSON must be valid and parseable

Resume Text:
{resume_text}
"""
        
        try:
            logger.info("Sending resume to Gemini for parsing")
            
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()
            
            # Remove markdown code blocks if present
            if result_text.startswith("```"):
                # Find first { and last }
                start = result_text.find("{")
                end = result_text.rfind("}") + 1
                if start != -1 and end > start:
                    result_text = result_text[start:end]
            
            # Parse JSON
            resume_data = json.loads(result_text)
            
            logger.info(
                "Resume parsed successfully",
                name=resume_data.get("name"),
                skills_count=len(resume_data.get("skills", [])),
                projects_count=len(resume_data.get("projects", [])),
            )
            
            return resume_data
            
        except json.JSONDecodeError as e:
            logger.error("Failed to parse Gemini JSON response", error=str(e), response=result_text[:500])
            raise ValueError(f"Failed to parse resume: Invalid JSON response from AI")
        except Exception as e:
            logger.error("Failed to parse resume with Gemini", error=str(e))
            raise ValueError(f"Failed to parse resume: {str(e)}")
    
    async def parse_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """Parse resume PDF into structured data.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Structured resume data
        """
        # Extract text from PDF
        resume_text = self.extract_text_from_pdf(pdf_path)
        
        if not resume_text or len(resume_text.strip()) < 100:
            raise ValueError("Resume appears to be empty or too short")
        
        # Parse with Gemini
        resume_data = await self.parse_resume_with_gemini(resume_text)
        
        # Validate required fields
        required_fields = ["name", "contacts", "education", "skills"]
        missing_fields = [f for f in required_fields if not resume_data.get(f)]
        
        if missing_fields:
            raise ValueError(f"Resume is missing required fields: {', '.join(missing_fields)}")
        
        return resume_data
