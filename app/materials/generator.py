"""Resume and cover letter generation."""
from pathlib import Path
from typing import Optional
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from app.core.logging import get_logger

logger = get_logger(__name__)


class MaterialsGenerator:
    """Generate tailored resume and cover letter."""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_styles()
    
    def _setup_styles(self):
        """Setup custom styles for PDF generation."""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=16,
            textColor='#000000',
            spaceAfter=12,
            alignment=TA_CENTER,
            bold=True,
        ))
        
        self.styles.add(ParagraphStyle(
            name='SectionHeading',
            parent=self.styles['Heading2'],
            fontSize=12,
            textColor='#000000',
            spaceAfter=6,
            spaceBefore=12,
            bold=True,
        ))
    
    def generate_resume(
        self,
        resume_facts: dict,
        job_title: str,
        company: str,
        keywords: list[str],
        output_path: Path,
    ) -> Path:
        """
        Generate tailored resume PDF.
        
        Args:
            resume_facts: Structured resume data
            job_title: Job title to tailor for
            company: Company name
            keywords: Keywords from job description
            output_path: Where to save PDF
        
        Returns:
            Path to generated PDF
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=0.5*inch,
            bottomMargin=0.5*inch,
        )
        
        story = []
        
        # Header - Name and contact
        name = resume_facts.get("name", "Your Name")
        story.append(Paragraph(name, self.styles['CustomTitle']))
        
        contacts = resume_facts.get("contacts", {})
        contact_line = " | ".join([
            contacts.get("email", ""),
            contacts.get("phone", ""),
            contacts.get("location", ""),
        ])
        story.append(Paragraph(contact_line, self.styles['Normal']))
        story.append(Spacer(1, 0.2*inch))
        
        # Education
        story.append(Paragraph("EDUCATION", self.styles['SectionHeading']))
        for edu in resume_facts.get("education", []):
            school = edu.get("school", "")
            degree = edu.get("degree", "")
            grad = edu.get("grad", "")
            story.append(Paragraph(
                f"<b>{school}</b> - {degree} (Expected {grad})",
                self.styles['Normal']
            ))
        story.append(Spacer(1, 0.1*inch))
        
        # Skills - prioritize keywords
        story.append(Paragraph("TECHNICAL SKILLS", self.styles['SectionHeading']))
        skills = resume_facts.get("skills", [])
        
        # Sort skills: prioritize those matching keywords
        keywords_lower = [k.lower() for k in keywords]
        priority_skills = [s for s in skills if s.lower() in keywords_lower]
        other_skills = [s for s in skills if s.lower() not in keywords_lower]
        sorted_skills = priority_skills + other_skills
        
        skills_text = ", ".join(sorted_skills)
        story.append(Paragraph(skills_text, self.styles['Normal']))
        story.append(Spacer(1, 0.1*inch))
        
        # Projects - prioritize those with matching tech
        story.append(Paragraph("PROJECTS", self.styles['SectionHeading']))
        projects = resume_facts.get("projects", [])
        
        # Sort projects by relevance
        def project_relevance(proj):
            tech = [t.lower() for t in proj.get("tech", [])]
            matches = sum(1 for k in keywords_lower if k in tech)
            return matches
        
        sorted_projects = sorted(projects, key=project_relevance, reverse=True)
        
        for proj in sorted_projects[:3]:  # Top 3 most relevant
            proj_name = proj.get("name", "")
            tech = ", ".join(proj.get("tech", []))
            story.append(Paragraph(
                f"<b>{proj_name}</b> | {tech}",
                self.styles['Normal']
            ))
            
            for bullet in proj.get("bullets", []):
                story.append(Paragraph(f"• {bullet}", self.styles['Normal']))
            
            story.append(Spacer(1, 0.05*inch))
        
        # Build PDF
        doc.build(story)
        
        logger.info(
            "Generated resume PDF",
            output=str(output_path),
            job_title=job_title,
            company=company,
        )
        
        return output_path
    
    def generate_cover_letter(
        self,
        resume_facts: dict,
        job_title: str,
        company: str,
        output_path: Path,
    ) -> Path:
        """
        Generate tailored cover letter.
        
        Args:
            resume_facts: Structured resume data
            job_title: Job title
            company: Company name
            output_path: Where to save text file
        
        Returns:
            Path to generated cover letter
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        name = resume_facts.get("name", "Your Name")
        contacts = resume_facts.get("contacts", {})
        email = contacts.get("email", "your.email@example.com")
        
        # Get education info
        education = resume_facts.get("education", [{}])[0]
        school = education.get("school", "University")
        degree = education.get("degree", "Computer Science")
        
        # Get top project
        projects = resume_facts.get("projects", [])
        top_project = projects[0] if projects else {"name": "recent project", "tech": []}
        
        cover_letter = f"""Dear Hiring Manager,

I am writing to express my strong interest in the {job_title} position at {company}. As a {degree} student at {school}, I am excited about the opportunity to contribute to your team and gain valuable industry experience.

Through my coursework and personal projects, I have developed strong technical skills that align well with this role. In my project "{top_project.get('name', 'recent work')}", I gained hands-on experience with {', '.join(top_project.get('tech', ['various technologies'])[:3])}, which I believe would be valuable for this position.

I am particularly drawn to {company} because of your innovative approach and commitment to excellence. I am eager to learn from your experienced team and contribute my skills, enthusiasm, and fresh perspective to your projects.

I would welcome the opportunity to discuss how my background and interests align with the needs of your team. Thank you for considering my application.

Sincerely,
{name}
{email}
"""
        
        with open(output_path, 'w') as f:
            f.write(cover_letter)
        
        logger.info(
            "Generated cover letter",
            output=str(output_path),
            job_title=job_title,
            company=company,
        )
        
        return output_path
