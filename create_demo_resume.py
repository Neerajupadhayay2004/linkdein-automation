"""
Script to generate a demo resume DOCX file for testing.
Run this to create resumes/demo_resume.docx
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH


def create_demo_resume():
    """Create a realistic demo resume DOCX file."""
    doc = Document()

    # Title / Name
    title = doc.add_heading("John Smith", level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Contact info
    contact = doc.add_paragraph()
    contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact.add_run("john.smith@email.com | (555) 123-4567 | LinkedIn: linkedin.com/in/johnsmith")

    # Professional Summary
    doc.add_heading("Professional Summary", level=1)
    doc.add_paragraph(
        "Results-driven Software Engineer with 8+ years of experience in designing, "
        "developing, and deploying enterprise applications. Proficient in Java, Python, "
        "SQL, and cloud technologies. Strong background in Agile methodologies, "
        "data analysis, and cross-functional team collaboration."
    )

    # Technical Skills
    doc.add_heading("Technical Skills", level=1)
    doc.add_paragraph(
        "Java, Python, SQL, JavaScript, Spring Boot, Hibernate, REST APIs, "
        "Microservices, AWS, Docker, Kubernetes, Git, Jenkins, Jira, Agile, "
        "Scrum, PostgreSQL, MySQL, MongoDB, Power BI, Tableau, Excel, "
        "Data Analysis, ETL, Pandas, NumPy"
    )

    # Professional Experience
    doc.add_heading("Professional Experience", level=1)

    # Job 1
    p = doc.add_paragraph()
    p.add_run("Senior Java Developer").bold = True
    doc.add_paragraph("ABC Technologies, Dallas, TX | Jan 2021 – Present")
    bullets = [
        "Designed and developed microservices-based architecture using Spring Boot and Java 11",
        "Built RESTful APIs serving 10K+ daily requests with 99.9% uptime",
        "Led migration of legacy monolithic application to cloud-native microservices on AWS",
        "Implemented CI/CD pipelines using Jenkins and Docker, reducing deployment time by 40%",
        "Mentored team of 5 junior developers and conducted code reviews",
        "Collaborated with business analysts to translate requirements into technical specifications",
    ]
    for bullet in bullets:
        doc.add_paragraph(bullet, style="List Bullet")

    # Job 2
    p = doc.add_paragraph()
    p.add_run("Java Developer").bold = True
    doc.add_paragraph("XYZ Solutions, Houston, TX | Mar 2018 – Dec 2020")
    bullets = [
        "Developed enterprise Java applications using Spring Framework and Hibernate ORM",
        "Created data processing pipelines handling 1M+ records daily using Apache Kafka",
        "Implemented role-based access control and security features using Spring Security",
        "Wrote comprehensive unit and integration tests achieving 85% code coverage",
        "Worked in Agile/Scrum environment with 2-week sprint cycles",
    ]
    for bullet in bullets:
        doc.add_paragraph(bullet, style="List Bullet")

    # Job 3
    p = doc.add_paragraph()
    p.add_run("Software Developer").bold = True
    doc.add_paragraph("Tech Corp, Austin, TX | Jun 2016 – Feb 2018")
    bullets = [
        "Developed web applications using Java, JavaScript, and SQL Server",
        "Created reports and dashboards using Power BI for business stakeholders",
        "Performed data analysis using SQL queries and Python scripts",
        "Participated in requirements gathering sessions with project managers and clients",
    ]
    for bullet in bullets:
        doc.add_paragraph(bullet, style="List Bullet")

    # Education
    doc.add_heading("Education", level=1)
    p = doc.add_paragraph()
    p.add_run("Master of Science in Computer Science").bold = True
    doc.add_paragraph("University of Texas at Dallas, 2016")
    p = doc.add_paragraph()
    p.add_run("Bachelor of Science in Information Technology").bold = True
    doc.add_paragraph("State University, 2014")

    # Certifications
    doc.add_heading("Certifications", level=1)
    doc.add_paragraph("AWS Certified Solutions Architect – Associate", style="List Bullet")
    doc.add_paragraph("Oracle Certified Professional Java SE 11", style="List Bullet")

    # Save
    output_path = Path(__file__).parent / "resumes" / "demo_resume.docx"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    print(f"✅ Demo resume created at: {output_path}")
    return output_path


if __name__ == "__main__":
    create_demo_resume()
