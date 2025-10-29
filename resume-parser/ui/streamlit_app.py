"""
Streamlit UI for Resume Parser.
Provides a web interface for uploading and viewing parsed resume data.
"""

import json
import logging
import time
from pathlib import Path
from typing import Any, Dict, Optional

import requests
import streamlit as st

# Configure page
st.set_page_config(
    page_title="Resume Parser",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Configuration
API_BASE_URL = "http://127.0.0.1:8001"
MAX_FILE_SIZE_MB = 10
SUPPORTED_FORMATS = ["pdf", "docx"]

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def check_api_health() -> bool:
    """Check if the API is running."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False


def upload_resume(file_content: bytes, filename: str) -> Optional[Dict[str, Any]]:
    """
    Upload resume to API for processing.

    Args:
        file_content (bytes): File content
        filename (str): Original filename

    Returns:
        Optional[Dict[str, Any]]: API response or None if failed
    """
    try:
        files = {"file": (filename, file_content, "application/octet-stream")}

        with st.spinner(f"Processing {filename}..."):
            response = requests.post(
                f"{API_BASE_URL}/api/upload",
                files=files,
                timeout=600  # 10 minutes timeout for Qwen model processing
            )

        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Upload failed: {response.json().get('detail', 'Unknown error')}")
            return None

    except requests.exceptions.RequestException as e:
        st.error(f"Network error: {str(e)}")
        return None
    except Exception as e:
        st.error(f"Unexpected error: {str(e)}")
        return None


def get_resume_data(document_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve resume data by document ID.

    Args:
        document_id (str): Document ID

    Returns:
        Optional[Dict[str, Any]]: Resume data or None if failed
    """
    try:
        response = requests.get(f"{API_BASE_URL}/api/resume/{document_id}")

        if response.status_code == 200:
            return response.json()
        elif response.status_code == 404:
            st.error("Resume not found")
            return None
        else:
            st.error(f"Failed to retrieve resume: {response.json().get('detail', 'Unknown error')}")
            return None

    except requests.exceptions.RequestException as e:
        st.error(f"Network error: {str(e)}")
        return None


def list_resumes() -> Optional[Dict[str, Any]]:
    """List all resumes."""
    try:
        response = requests.get(f"{API_BASE_URL}/api/resumes")

        if response.status_code == 200:
            return response.json()
        else:
            st.error("Failed to list resumes")
            return None

    except requests.exceptions.RequestException as e:
        st.error(f"Network error: {str(e)}")
        return None


def display_contact_info(contact_info: Dict[str, Any]):
    """Display contact information."""
    st.subheader("Contact Information")

    col1, col2 = st.columns(2)

    with col1:
        if contact_info.get("name"):
            st.write(f"**Name:** {contact_info['name']}")
        if contact_info.get("email"):
            st.write(f"**Email:** {contact_info['email']}")
        if contact_info.get("phone"):
            st.write(f"**Phone:** {contact_info['phone']}")
        if contact_info.get("location"):
            st.write(f"**Location:** {contact_info['location']}")

    with col2:
        if contact_info.get("linkedin"):
            st.write(f"**LinkedIn:** [{contact_info['linkedin']}]({contact_info['linkedin']})")
        if contact_info.get("github"):
            st.write(f"**GitHub:** [{contact_info['github']}]({contact_info['github']})")
        if contact_info.get("website"):
            st.write(f"**Website:** [{contact_info['website']}]({contact_info['website']})")


def display_work_experience(work_experience: list):
    """Display work experience."""
    if not work_experience:
        return

    st.subheader("Work Experience")

    for i, job in enumerate(work_experience):
        with st.expander(f"{job.get('role', 'Unknown Role')} at {job.get('company', 'Unknown Company')}"):
            col1, col2 = st.columns(2)

            with col1:
                if job.get("company"):
                    st.write(f"**Company:** {job['company']}")
                if job.get("role"):
                    st.write(f"**Role:** {job['role']}")
                if job.get("location"):
                    st.write(f"**Location:** {job['location']}")

            with col2:
                if job.get("start_date"):
                    st.write(f"**Start Date:** {job['start_date']}")
                if job.get("end_date"):
                    st.write(f"**End Date:** {job['end_date']}")
                if job.get("duration"):
                    st.write(f"**Duration:** {job['duration']}")

            if job.get("responsibilities"):
                st.write("**Responsibilities:**")
                for responsibility in job["responsibilities"]:
                    st.write(f"• {responsibility}")

            if job.get("technologies"):
                st.write(f"**Technologies:** {', '.join(job['technologies'])}")


def display_education(education: list):
    """Display education."""
    if not education:
        return

    st.subheader("Education")

    for edu in education:
        with st.expander(f"{edu.get('degree', 'Unknown Degree')} at {edu.get('institution', 'Unknown Institution')}"):
            col1, col2 = st.columns(2)

            with col1:
                if edu.get("institution"):
                    st.write(f"**Institution:** {edu['institution']}")
                if edu.get("degree"):
                    st.write(f"**Degree:** {edu['degree']}")
                if edu.get("field_of_study"):
                    st.write(f"**Field of Study:** {edu['field_of_study']}")
                if edu.get("location"):
                    st.write(f"**Location:** {edu['location']}")

            with col2:
                if edu.get("start_date"):
                    st.write(f"**Start Date:** {edu['start_date']}")
                if edu.get("end_date"):
                    st.write(f"**End Date:** {edu['end_date']}")
                if edu.get("gpa"):
                    st.write(f"**GPA:** {edu['gpa']}")

            if edu.get("achievements"):
                st.write("**Achievements:**")
                for achievement in edu["achievements"]:
                    st.write(f"• {achievement}")


def display_skills(skills: Dict[str, Any]):
    """Display skills."""
    if not any(skills.values()):
        return

    st.subheader("Skills")

    col1, col2 = st.columns(2)

    with col1:
        if skills.get("technical_skills"):
            st.write("**Technical Skills:**")
            st.write(", ".join(skills["technical_skills"]))

        if skills.get("programming_languages"):
            st.write("**Programming Languages:**")
            st.write(", ".join(skills["programming_languages"]))

        if skills.get("frameworks"):
            st.write("**Frameworks:**")
            st.write(", ".join(skills["frameworks"]))

    with col2:
        if skills.get("tools"):
            st.write("**Tools:**")
            st.write(", ".join(skills["tools"]))

        if skills.get("databases"):
            st.write("**Databases:**")
            st.write(", ".join(skills["databases"]))

        if skills.get("soft_skills"):
            st.write("**Soft Skills:**")
            st.write(", ".join(skills["soft_skills"]))


def display_certifications(certifications: list):
    """Display certifications."""
    if not certifications:
        return

    st.subheader("Certifications")

    for cert in certifications:
        with st.expander(cert.get('name', 'Unknown Certification')):
            col1, col2 = st.columns(2)

            with col1:
                if cert.get("issuer"):
                    st.write(f"**Issuer:** {cert['issuer']}")
                if cert.get("date_issued"):
                    st.write(f"**Date Issued:** {cert['date_issued']}")

            with col2:
                if cert.get("expiry_date"):
                    st.write(f"**Expiry Date:** {cert['expiry_date']}")
                if cert.get("credential_id"):
                    st.write(f"**Credential ID:** {cert['credential_id']}")

            if cert.get("url"):
                st.write(f"**Verification URL:** [{cert['url']}]({cert['url']})")


def display_additional_sections(resume_data: Dict[str, Any]):
    """Display additional sections."""
    col1, col2 = st.columns(2)

    with col1:
        if resume_data.get("projects"):
            st.subheader("Projects")
            for project in resume_data["projects"]:
                with st.expander(project.get('name', 'Unknown Project')):
                    if project.get("description"):
                        st.write(f"**Description:** {project['description']}")
                    if project.get("technologies"):
                        st.write(f"**Technologies:** {', '.join(project['technologies'])}")
                    if project.get("url"):
                        st.write(f"**URL:** [{project['url']}]({project['url']})")

        if resume_data.get("awards"):
            st.subheader("🥇 Awards")
            for award in resume_data["awards"]:
                st.write(f"• {award}")

    with col2:
        if resume_data.get("publications"):
            st.subheader("📚 Publications")
            for publication in resume_data["publications"]:
                st.write(f"• {publication}")

        if resume_data.get("volunteer_work"):
            st.subheader("🤝 Volunteer Work")
            for volunteer in resume_data["volunteer_work"]:
                with st.expander(volunteer.get('organization', 'Unknown Organization')):
                    if volunteer.get("role"):
                        st.write(f"**Role:** {volunteer['role']}")
                    if volunteer.get("duration"):
                        st.write(f"**Duration:** {volunteer['duration']}")
                    if volunteer.get("description"):
                        st.write(f"**Description:** {volunteer['description']}")


def main():
    """Main Streamlit application."""
    st.title("Resume Parser")
    st.markdown("Upload your resume to extract structured information using AI")

    # Check API health
    if not check_api_health():
        st.error("WARNING: API is not available. Please make sure the FastAPI server is running.")
        st.stop()

    # Sidebar
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox("Choose a page", ["Upload Resume", "View Resumes", "About"])

    if page == "Upload Resume":
        st.header("Upload Resume")

        # File uploader
        uploaded_file = st.file_uploader(
            "Choose a resume file",
            type=SUPPORTED_FORMATS,
            help=f"Supported formats: {', '.join(SUPPORTED_FORMATS).upper()}. Max size: {MAX_FILE_SIZE_MB}MB"
        )

        if uploaded_file is not None:
            # Validate file size
            file_size_mb = len(uploaded_file.getvalue()) / (1024 * 1024)

            if file_size_mb > MAX_FILE_SIZE_MB:
                st.error(f"File too large: {file_size_mb:.1f}MB. Maximum size: {MAX_FILE_SIZE_MB}MB")
                return

            # Display file info
            st.info(f"File: {uploaded_file.name} ({file_size_mb:.1f}MB)")

            # Process button
            if st.button("Process Resume", type="primary"):
                # Upload and process
                result = upload_resume(uploaded_file.getvalue(), uploaded_file.name)

                if result and result.get("success"):
                    st.success(f"Resume processed successfully in {result.get('processing_time', 0):.2f} seconds!")

                    # Store document ID in session state
                    st.session_state.current_document_id = result.get("document_id")

                    # Display results
                    if result.get("resume_data"):
                        display_resume_data(result["resume_data"])

    elif page == "View Resumes":
        st.header("Previously Processed Resumes")

        # Get document ID input
        document_id = st.text_input("Enter Document ID to view specific resume:")

        if document_id:
            resume_data = get_resume_data(document_id)
            if resume_data:
                display_resume_data(resume_data)

        # List all resumes
        st.subheader("All Resumes")
        resumes_data = list_resumes()

        if resumes_data and resumes_data.get("resumes"):
            for resume in resumes_data["resumes"]:
                with st.expander(f"{resume.get('filename', 'Unknown')} - {resume.get('contact_name', 'Unknown')}"):
                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.write(f"**Document ID:** {resume.get('document_id')}")
                        st.write(f"**Email:** {resume.get('contact_email', 'Not provided')}")

                    with col2:
                        st.write(f"**Upload Date:** {resume.get('upload_timestamp', 'Unknown')}")
                        st.write(f"**Format:** {resume.get('file_format', 'Unknown').upper()}")

                    with col3:
                        confidence = resume.get('confidence_score')
                        if confidence is not None:
                            st.write(f"**Confidence:** {confidence:.1%}")

                        if st.button(f"View Details", key=f"view_{resume.get('document_id')}"):
                            st.session_state.view_document_id = resume.get('document_id')
                            st.experimental_rerun()

        # Check if we need to display specific resume
        if hasattr(st.session_state, 'view_document_id'):
            st.subheader("Resume Details")
            resume_data = get_resume_data(st.session_state.view_document_id)
            if resume_data:
                display_resume_data(resume_data)

    elif page == "About":
        st.header("About Resume Parser")

        st.markdown("""
        ### What is Resume Parser?
        
        Resume Parser is an AI-powered application that extracts structured information from resume documents (PDF and DOCX formats). 
        It uses Large Language Models (LLM) to intelligently parse and organize resume content into structured data.
        
        ### Features
        
        - **Multi-format Support**: PDF and DOCX resume parsing
        - **AI-Powered Extraction**: Uses advanced LLM for accurate data extraction
        - **Structured Output**: Organizes data into categories like contact info, experience, education, skills, etc.
        - **REST API**: Full API access for integration with other systems
        - **Web Interface**: User-friendly Streamlit interface
        - **Data Persistence**: Stores processed resumes for future retrieval
        
        ### Extracted Information
        
        - Contact Information (Name, Email, Phone, Location, Social Links)
        - Professional Summary/Objective
        - Work Experience (Company, Role, Duration, Responsibilities, Technologies)
        - Education (Institution, Degree, Dates, Achievements)
        - Skills (Technical, Programming Languages, Frameworks, Tools, Soft Skills)
        - Certifications
        - Projects, Awards, Publications, Volunteer Work
        
        ### 🔧 Technical Stack
        
        - **Backend**: FastAPI with Python
        - **AI/ML**: OpenAI GPT / Anthropic Claude
        - **Frontend**: Streamlit
        - **Document Processing**: PyPDF2, pdfplumber, python-docx
        - **Data Validation**: Pydantic
        - **Storage**: JSON file-based storage
        
        ### Getting Started
        
        1. Upload your resume using the "Upload Resume" page
        2. Wait for AI processing (usually takes 10-30 seconds)
        3. View the extracted structured data
        4. Access previously processed resumes anytime
        
        ### API Documentation
        
        Full API documentation is available at `/docs` when running the FastAPI server.
        """)

        # Display current stats
        try:
            response = requests.get(f"{API_BASE_URL}/api/stats")
            if response.status_code == 200:
                stats = response.json()

                st.subheader("Current Statistics")

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric("Total Documents", stats.get("storage", {}).get("total_documents", 0))

                with col2:
                    avg_confidence = stats.get("storage", {}).get("average_confidence_score", 0)
                    st.metric("Avg Confidence", f"{avg_confidence:.1%}")

                with col3:
                    storage_size = stats.get("storage", {}).get("storage_file_size", 0) / 1024
                    st.metric("Storage Size", f"{storage_size:.1f} KB")

        except:
            pass


def display_resume_data(resume_data: Dict[str, Any]):
    """Display complete resume data."""
    st.subheader("Extracted Resume Data")

    # Metadata
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Document ID", resume_data.get("document_id", "Unknown")[:8] + "...")
    with col2:
        confidence = resume_data.get("confidence_score")
        if confidence:
            st.metric("Confidence Score", f"{confidence:.1%}")
    with col3:
        st.metric("File Format", resume_data.get("file_format", "Unknown").upper())

    # Professional summary
    if resume_data.get("professional_summary"):
        st.subheader("Professional Summary")
        st.write(resume_data["professional_summary"])

    # Main sections
    display_contact_info(resume_data.get("contact_info", {}))
    display_work_experience(resume_data.get("work_experience", []))
    display_education(resume_data.get("education", []))
    display_skills(resume_data.get("skills", {}))
    display_certifications(resume_data.get("certifications", []))
    display_additional_sections(resume_data)

    # Raw data expander
    with st.expander("🔍 View Raw JSON Data"):
        st.json(resume_data)


if __name__ == "__main__":
    main()
