"""
Example usage of the Resume Parser API.
Demonstrates how to use the API endpoints programmatically.
"""

import json
import time
from pathlib import Path

import requests

# Configuration
API_BASE_URL = "http://127.0.0.1:8000"


def check_api_health():
    """Check if the API is running."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            print("SUCCESS: API is running")
            return True
        else:
            print("ERROR: API health check failed")
            return False
    except requests.exceptions.RequestException as e:
        print(f"ERROR: API is not accessible: {e}")
        return False


def upload_resume(file_path):
    """Upload and process a resume."""
    if not Path(file_path).exists():
        print(f"ERROR: File not found: {file_path}")
        return None

    print(f"Uploading {file_path}...")

    with open(file_path, 'rb') as file:
        files = {'file': (Path(file_path).name, file, 'application/octet-stream')}

        try:
            response = requests.post(
                f"{API_BASE_URL}/api/upload",
                files=files,
                timeout=600  # 10 minutes timeout for Qwen model processing
            )

            if response.status_code == 200:
                result = response.json()
                print(f"SUCCESS: Upload successful! Document ID: {result['document_id']}")
                print(f"Processing time: {result['processing_time']:.2f} seconds")
                return result
            else:
                error_detail = response.json().get('detail', 'Unknown error')
                print(f"ERROR: Upload failed: {error_detail}")
                return None

        except requests.exceptions.RequestException as e:
            print(f"ERROR: Network error: {e}")
            return None


def get_resume(document_id):
    """Retrieve resume data by document ID."""
    print(f"Retrieving resume: {document_id}")

    try:
        response = requests.get(f"{API_BASE_URL}/api/resume/{document_id}")

        if response.status_code == 200:
            print("SUCCESS: Resume retrieved successfully")
            return response.json()
        elif response.status_code == 404:
            print("ERROR: Resume not found")
            return None
        else:
            error_detail = response.json().get('detail', 'Unknown error')
            print(f"ERROR: Retrieval failed: {error_detail}")
            return None

    except requests.exceptions.RequestException as e:
        print(f"ERROR: Network error: {e}")
        return None


def list_resumes():
    """List all processed resumes."""
    print("Listing all resumes...")

    try:
        response = requests.get(f"{API_BASE_URL}/api/resumes")

        if response.status_code == 200:
            data = response.json()
            resumes = data['resumes']
            print(f"SUCCESS: Found {len(resumes)} resumes")

            for resume in resumes:
                print(f"  - {resume['filename']} - {resume['contact_name']} ({resume['document_id'][:8]}...)")

            return data
        else:
            print("ERROR: Failed to list resumes")
            return None

    except requests.exceptions.RequestException as e:
        print(f"ERROR: Network error: {e}")
        return None


def display_resume_summary(resume_data):
    """Display a summary of extracted resume data."""
    print("\n" + "="*50)
    print("RESUME SUMMARY")
    print("="*50)

    # Contact Info
    contact = resume_data.get('contact_info', {})
    if contact.get('name'):
        print(f"Name: {contact['name']}")
    if contact.get('email'):
        print(f"Email: {contact['email']}")
    if contact.get('phone'):
        print(f"Phone: {contact['phone']}")
    if contact.get('location'):
        print(f"Location: {contact['location']}")

    # Professional Summary
    if resume_data.get('professional_summary'):
        print(f"\nSummary: {resume_data['professional_summary'][:100]}...")

    # Work Experience
    work_exp = resume_data.get('work_experience', [])
    if work_exp:
        print(f"\nWork Experience ({len(work_exp)} entries):")
        for i, job in enumerate(work_exp[:3], 1):  # Show first 3
            company = job.get('company', 'Unknown Company')
            role = job.get('role', 'Unknown Role')
            print(f"  {i}. {role} at {company}")

    # Education
    education = resume_data.get('education', [])
    if education:
        print(f"\nEducation ({len(education)} entries):")
        for i, edu in enumerate(education[:2], 1):  # Show first 2
            degree = edu.get('degree', 'Unknown Degree')
            institution = edu.get('institution', 'Unknown Institution')
            print(f"  {i}. {degree} from {institution}")

    # Skills
    skills = resume_data.get('skills', {})
    if skills.get('technical_skills'):
        print(f"\nTechnical Skills: {', '.join(skills['technical_skills'][:5])}")
    if skills.get('programming_languages'):
        print(f"Programming: {', '.join(skills['programming_languages'][:5])}")

    # Confidence Score
    confidence = resume_data.get('confidence_score')
    if confidence:
        print(f"\nConfidence Score: {confidence:.1%}")

    print("="*50)


def main():
    """Main example function."""
    print("Resume Parser API Example")
    print("="*30)

    # Check API health
    if not check_api_health():
        return

    # Example usage - replace with your resume file path
    resume_file = "sample_resume.pdf"  # Change this to your resume file

    # Upload resume (if file exists)
    if Path(resume_file).exists():
        result = upload_resume(resume_file)

        if result and result.get('success'):
            document_id = result['document_id']

            # Get the processed resume data
            resume_data = get_resume(document_id)

            if resume_data:
                display_resume_summary(resume_data)

        print()
    else:
        print(f"INFO: Sample file {resume_file} not found. Skipping upload example.")

    # List existing resumes
    list_resumes()

    # Get statistics
    try:
        response = requests.get(f"{API_BASE_URL}/api/stats")
        if response.status_code == 200:
            stats = response.json()
            storage_stats = stats.get('storage', {})
            print(f"\nStatistics:")
            print(f"  - Total documents: {storage_stats.get('total_documents', 0)}")
            print(f"  - Average confidence: {storage_stats.get('average_confidence_score', 0):.1%}")
            print(f"  - Storage size: {storage_stats.get('storage_file_size', 0)} bytes")
    except:
        pass


if __name__ == "__main__":
    main()
