"""
LLM integration service for extracting structured resume data from text.
Supports OpenAI GPT and Anthropic Claude APIs with proper error handling and retry logic.
"""

import json
import logging
import time
from datetime import datetime
from typing import Any, Dict, Optional

# LLM clients (will be installed)
try:
    import openai
except ImportError:
    openai = None

try:
    import anthropic
except ImportError:
    anthropic = None

try:
    import requests
except ImportError:
    requests = None

# Models
from app.models import (Certification, ContactInfo, Education, ResumeData,
                        Skills, WorkExperience)


class LLMExtractionError(Exception):
    """Custom exception for LLM extraction errors."""
    pass


class LLMService:
    """
    Service for extracting structured resume data using Large Language Models.
    Supports multiple LLM providers with consistent interface.
    """

    def __init__(self, provider: str, model_name: str, api_key: str = "",
                 max_tokens: int = 2000, temperature: float = 0.1,
                 base_url: str = None):
        """
        Initialize LLM service.

        Args:
            provider (str): LLM provider ('openai', 'anthropic', or 'ollama')
            model_name (str): Model name to use
            api_key (str): API key for the service (not needed for Ollama)
            max_tokens (int): Maximum tokens for response
            temperature (float): Temperature for generation
            base_url (str): Base URL for Ollama (http://localhost:11434)
        """
        self.provider = provider.lower()
        self.model_name = model_name
        self.api_key = api_key
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.base_url = base_url or "http://localhost:11434"
        self.logger = logging.getLogger(__name__)

        # Initialize client based on provider
        self._init_client()

    def _init_client(self) -> None:
        """Initialize the appropriate LLM client."""
        if self.provider == 'openai':
            if openai is None:
                raise LLMExtractionError("OpenAI package not installed")
            self.client = openai.OpenAI(api_key=self.api_key)

        elif self.provider == 'anthropic':
            if anthropic is None:
                raise LLMExtractionError("Anthropic package not installed")
            self.client = anthropic.Anthropic(api_key=self.api_key)

        elif self.provider == 'ollama':
            if requests is None:
                raise LLMExtractionError("Requests package not installed")
            self.client = None  # We'll use requests directly for Ollama

        else:
            raise LLMExtractionError(f"Unsupported LLM provider: {self.provider}")

    def _get_extraction_prompt(self, resume_text: str) -> str:
        """
        Generate the prompt for resume data extraction.

        Args:
            resume_text (str): Raw resume text

        Returns:
            str: Formatted extraction prompt
        """
        if self.provider == 'ollama':
            # Qwen-optimized extraction prompt
            return f"""<|im_start|>system
You are a data extraction assistant. Extract information from resumes into JSON format. Extract only what is actually written in the text. Do not make up any information.
<|im_end|>
<|im_start|>user
Extract information from this resume and return as JSON:

{resume_text}

Return JSON with this structure:
{{
  "contact_info": {{
    "name": null,
    "email": null, 
    "phone": null,
    "location": null,
    "linkedin": null,
    "github": null,
    "website": null
  }},
  "professional_summary": null,
  "work_experience": [],
  "education": [],
  "skills": {{
    "technical_skills": [],
    "programming_languages": [],
    "frameworks": [],
    "tools": [],
    "databases": [],
    "soft_skills": [],
    "languages": []
  }},
  "certifications": [],
  "languages": [],
  "projects": [],
  "awards": [],
  "publications": [],
  "volunteer_work": []
}}

Instructions:
- Find the person's name, email, phone from the header
- Extract work experience from job history (company names, roles, dates)
- Extract education from degree information (universities, degrees)
- Extract skills from skills section
- Extract certifications from certification section
- For awards: extract as simple strings, not objects
- For all lists: use simple strings or objects as specified in the structure
- Use null if information is not found
- Copy text exactly as written
<|im_end|>
<|im_start|>assistant

Example format:
{{
  "contact_info": {{"name": "exact name from text", "email": "exact email", "phone": "exact phone"}},
  "work_experience": [{{"company": "exact company name", "role": "exact job title"}}],
  "education": [{{"institution": "exact school name", "degree": "exact degree"}}],
  "skills": {{"programming_languages": ["exact languages"], "tools": ["exact tools"]}},
  "certifications": [{{"name": "exact certification name"}}]
}}
8. ONLY extract certifications that are explicitly listed
9. If information is missing, use null - DO NOT make up data

STEP-BY-STEP CONTACT EXTRACTION:
1. Find the person's name at the very beginning of the resume text
2. Look for email addresses in the contact section (contains @ symbol)
3. Look for phone numbers in the contact section (numbers with + or -)
4. Extract EXACTLY as written, do not modify or assume

MANDATORY SECTIONS TO EXTRACT:
- Contact info from header (name, email, phone, location)
- Professional summary from "PROFILE SUMMARY"
- ALL companies from "WORK HISTORY" with responsibilities
- ALL degrees from "EDUCATION" section
- Skills from "TECHNICAL SKILLS & CERTIFICATIONS" as OBJECT with arrays
- Programming languages from "Scripting & Automation:" into array
- Tools from "Performance Tools:" into tools array
- Databases from "Databases:" into databases array
- Certifications from "Certifications:" into certifications array

Extract the information and return ONLY the JSON object below with ALL fields filled:
{{
    "contact_info": {{"name": null, "email": null, "phone": null, "location": null, "linkedin": null, "github": null, "website": null}},
    "professional_summary": null,
    "work_experience": [],
    "education": [],
    "skills": {{"technical_skills": [], "programming_languages": [], "frameworks": [], "tools": [], "databases": [], "soft_skills": [], "languages": []}},
    "certifications": [],
    "languages": [],
    "projects": [],
    "awards": [],
    "publications": [],
    "volunteer_work": []
}}"""
        else:
            # Original prompt for OpenAI/Anthropic
            return f"""
You are an expert resume parser. Extract structured information from the following resume text and return it as a JSON object.

IMPORTANT INSTRUCTIONS:
1. Extract ALL available information, even if fields seem empty
2. Use null for missing information, not empty strings
3. For dates, preserve the original format from the resume
4. For work experience and education, create separate objects for each entry
5. Be thorough in extracting responsibilities, skills, and achievements
6. ALWAYS use arrays [] for work_experience, education, certifications, languages, projects, awards, publications, and volunteer_work - even if there's only one item
7. Return ONLY valid JSON, no additional text or explanations

Expected JSON structure:
{{
    "contact_info": {{
        "name": "Full Name",
        "email": "email@example.com",
        "phone": "phone number",
        "location": "location/address",
        "linkedin": "LinkedIn URL",
        "github": "GitHub URL",
        "website": "personal website URL"
    }},
    "professional_summary": "Professional summary or objective statement",
    "work_experience": [
        {{
            "company": "Company Name",
            "role": "Job Title",
            "start_date": "Start Date",
            "end_date": "End Date or Present",
            "duration": "Duration of employment",
            "location": "Work location",
            "responsibilities": ["responsibility 1", "responsibility 2"],
            "technologies": ["tech 1", "tech 2"]
        }}
    ],
    "education": [
        {{
            "institution": "Institution Name",
            "degree": "Degree Type and Field",
            "field_of_study": "Major/Specialization",
            "start_date": "Start Date",
            "end_date": "End Date",
            "gpa": "GPA if mentioned",
            "location": "Institution location",
            "achievements": ["achievement 1", "achievement 2"]
        }}
    ],
    "skills": {{
        "technical_skills": ["skill1", "skill2"],
        "programming_languages": ["language1", "language2"],
        "frameworks": ["framework1", "framework2"],
        "tools": ["tool1", "tool2"],
        "databases": ["database1", "database2"],
        "soft_skills": ["soft skill1", "soft skill2"],
        "languages": ["language1", "language2"]
    }},
    "certifications": [
        {{
            "name": "Certification Name",
            "issuer": "Issuing Organization",
            "date_issued": "Date Issued",
            "expiry_date": "Expiry Date",
            "credential_id": "Credential ID",
            "url": "Verification URL"
        }}
    ],
    "languages": ["spoken language1", "spoken language2"],
    "projects": [
        {{
            "name": "Project Name",
            "description": "Project Description",
            "technologies": ["tech1", "tech2"],
            "url": "Project URL"
        }}
    ],
    "awards": ["award1", "award2"],
    "publications": ["publication1", "publication2"],
    "volunteer_work": [
        {{
            "organization": "Organization Name",
            "role": "Volunteer Role",
            "duration": "Duration",
            "description": "Description of work"
        }}
    ]
}}

Resume Text:
{resume_text}

JSON Response:"""

    def _call_openai(self, prompt: str) -> str:
        """Call OpenAI API."""
        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are an expert resume parser that extracts structured information and returns valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                response_format={"type": "json_object"}  # Ensure JSON response
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            self.logger.error(f"OpenAI API call failed: {str(e)}")
            raise LLMExtractionError(f"OpenAI API error: {str(e)}")

    def _call_anthropic(self, prompt: str) -> str:
        """Call Anthropic Claude API."""
        try:
            response = self.client.messages.create(
                model=self.model_name,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            return response.content[0].text.strip()

        except Exception as e:
            self.logger.error(f"Anthropic API call failed: {str(e)}")
            raise LLMExtractionError(f"Anthropic API error: {str(e)}")

    def _call_ollama(self, prompt: str) -> str:
        """Call Ollama local API."""
        try:
            payload = {
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.0,     # Deterministic for structured data
                    "top_p": 0.9,           # Qwen works well with higher top_p
                    "top_k": 40,            # Higher for 7b model diversity
                    "num_predict": self.max_tokens,
                    "repeat_penalty": 1.1,   # Slightly higher for 7b model
                    "stop": ["<|im_end|>"],  # Stop at Qwen chat template end
                    "seed": 42,             # Fixed seed for consistency
                    "num_thread": 16,       # More threads for faster 7b inference
                    "num_gpu": 1,           # Use GPU acceleration
                    "num_ctx": 8192         # Context window for 7b model
                }
            }

            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=300  # 5 minutes timeout - faster for 7b model
            )

            if response.status_code != 200:
                raise LLMExtractionError(f"Ollama API returned status {response.status_code}")

            result = response.json()
            return result.get("response", "").strip()

        except Exception as e:
            self.logger.error(f"Ollama API call failed: {str(e)}")
            raise LLMExtractionError(f"Ollama API error: {str(e)}")

    def _extract_json_from_response(self, response: str) -> Dict[str, Any]:
        """
        Extract and parse JSON from LLM response.

        Args:
            response (str): Raw LLM response

        Returns:
            Dict[str, Any]: Parsed JSON data
        """
        try:
            # Try to parse directly first
            return json.loads(response)
        except json.JSONDecodeError:
            # Try to find JSON within the response
            start_idx = response.find('{')
            end_idx = response.rfind('}')

            if start_idx != -1 and end_idx != -1:
                json_str = response[start_idx:end_idx + 1]
                try:
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    pass

            raise LLMExtractionError("Could not parse JSON from LLM response")

    def _sanitize_extracted_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Sanitize extracted data to ensure proper array formats.

        Args:
            data (Dict[str, Any]): Extracted data

        Returns:
            Dict[str, Any]: Sanitized data
        """
        # List of fields that should always be arrays
        array_fields = ['work_experience', 'education', 'certifications', 'languages',
                        'projects', 'awards', 'publications', 'volunteer_work']

        for field in array_fields:
            if field in data:
                value = data[field]
                if value is None:
                    data[field] = []
                elif isinstance(value, dict):
                    # Single object, convert to array
                    data[field] = [value]
                elif not isinstance(value, list):
                    # Some other type, convert to empty array
                    data[field] = []

        # Sanitize nested arrays within work_experience and education
        if 'work_experience' in data and isinstance(data['work_experience'], list):
            for exp in data['work_experience']:
                if isinstance(exp, dict):
                    # Ensure responsibilities and technologies are arrays
                    for field in ['responsibilities', 'technologies']:
                        if field in exp:
                            value = exp[field]
                            if value is None:
                                exp[field] = []
                            elif isinstance(value, str):
                                # Single string, convert to array
                                exp[field] = [value]
                            elif not isinstance(value, list):
                                exp[field] = []
                        else:
                            exp[field] = []

        if 'education' in data and isinstance(data['education'], list):
            for edu in data['education']:
                if isinstance(edu, dict):
                    # Ensure achievements is an array
                    if 'achievements' in edu:
                        value = edu['achievements']
                        if value is None:
                            edu['achievements'] = []
                        elif isinstance(value, str):
                            # Single string, convert to array
                            edu['achievements'] = [value]
                        elif not isinstance(value, list):
                            edu['achievements'] = []
                    else:
                        edu['achievements'] = []

        # Handle skills field - ensure it's always a dictionary
        if 'skills' in data:
            if isinstance(data['skills'], list):
                # If skills is a list, convert to proper skills object
                skills_list = data['skills']
                data['skills'] = {
                    'technical_skills': [],
                    'programming_languages': [],
                    'frameworks': [],
                    'tools': [],
                    'databases': [],
                    'soft_skills': [],
                    'languages': []
                }
                # Try to categorize the skills from the list
                for skill in skills_list:
                    if isinstance(skill, str):
                        # Simple heuristic to categorize skills
                        skill_lower = skill.lower()
                        programming_langs = ['python', 'java', 'javascript', 'c++', 'c#',
                                             'php', 'ruby', 'go', 'rust', 'kotlin', 'swift']
                        databases = ['sql', 'mysql', 'postgresql', 'mongodb',
                                     'oracle', 'redis', 'cassandra']
                        frameworks = ['react', 'angular', 'vue', 'django',
                                      'flask', 'spring', 'express']
                        tools = ['docker', 'kubernetes', 'git', 'jenkins',
                                 'aws', 'azure', 'gcp']

                        if any(word in skill_lower for word in programming_langs):
                            data['skills']['programming_languages'].append(skill)
                        elif any(word in skill_lower for word in databases):
                            data['skills']['databases'].append(skill)
                        elif any(word in skill_lower for word in frameworks):
                            data['skills']['frameworks'].append(skill)
                        elif any(word in skill_lower for word in tools):
                            data['skills']['tools'].append(skill)
                        else:
                            data['skills']['technical_skills'].append(skill)
            elif not isinstance(data['skills'], dict):
                # If skills is neither list nor dict, create empty skills object
                data['skills'] = {
                    'technical_skills': [],
                    'programming_languages': [],
                    'frameworks': [],
                    'tools': [],
                    'databases': [],
                    'soft_skills': [],
                    'languages': []
                }

        # Ensure nested arrays in skills are arrays (if skills is now a dict)
        if 'skills' in data and isinstance(data['skills'], dict):
            skills_array_fields = ['technical_skills', 'programming_languages', 'frameworks',
                                   'tools', 'databases', 'soft_skills', 'languages']
            for field in skills_array_fields:
                if field in data['skills']:
                    value = data['skills'][field]
                    if value is None:
                        data['skills'][field] = []
                    elif isinstance(value, str):
                        # Single string, convert to array
                        data['skills'][field] = [value]
                    elif not isinstance(value, list):
                        data['skills'][field] = []
                else:
                    # Add missing fields
                    data['skills'][field] = []

        # Sanitize contact info
        if 'contact_info' in data and isinstance(data['contact_info'], dict):
            contact_info = data['contact_info']

            # Clean up invalid email addresses
            if 'email' in contact_info and contact_info['email']:
                email_value = str(contact_info['email']).strip()
                # Check if it's a valid email format or descriptive text
                if not self._is_valid_email_format(email_value):
                    contact_info['email'] = None

            # Clean up invalid phone numbers (optional - keep descriptive text as string)
            # For now, just ensure it's a string or None
            if 'phone' in contact_info and contact_info['phone'] is not None:
                if not isinstance(contact_info['phone'], str):
                    contact_info['phone'] = str(contact_info['phone'])

        # Fix awards field - convert dictionary objects to strings
        if 'awards' in data and isinstance(data['awards'], list):
            cleaned_awards = []
            for award in data['awards']:
                if isinstance(award, dict):
                    # Extract the award text from dictionary
                    if 'award' in award:
                        cleaned_awards.append(str(award['award']))
                    elif 'name' in award:
                        cleaned_awards.append(str(award['name']))
                    else:
                        # Use the first non-empty value from the dict
                        for value in award.values():
                            if value and isinstance(value, str):
                                cleaned_awards.append(str(value))
                                break
                elif isinstance(award, str):
                    cleaned_awards.append(award)
                elif award is not None:
                    cleaned_awards.append(str(award))
            data['awards'] = cleaned_awards

        return data

    def _is_valid_email_format(self, email_str: str) -> bool:
        """
        Check if a string looks like a valid email format.

        Args:
            email_str (str): String to check

        Returns:
            bool: True if it looks like an email
        """
        if not email_str or not isinstance(email_str, str):
            return False

        # Basic email validation - must contain @ and have reasonable format
        if '@' not in email_str:
            return False

        # Check for obvious descriptive text
        descriptive_patterns = [
            'not provided', 'not available', 'n/a', 'na', 'none', 'null',
            'email address', 'contact info', 'information', 'seems like',
            'no email', 'not found', 'missing'
        ]

        email_lower = email_str.lower()
        for pattern in descriptive_patterns:
            if pattern in email_lower:
                return False

        # Simple regex-like check for basic email structure
        parts = email_str.split('@')
        if len(parts) != 2:
            return False

        local, domain = parts
        if not local or not domain or '.' not in domain:
            return False

        return True

    def _validate_basic_structure(self, data: Dict[str, Any]) -> bool:
        """
        Validate that extracted data has basic required structure.

        Args:
            data (Dict[str, Any]): Extracted data

        Returns:
            bool: True if structure is valid
        """
        required_fields = ['contact_info', 'work_experience', 'education', 'skills']

        for field in required_fields:
            if field not in data:
                return False

        # Check contact_info is dict
        if not isinstance(data.get('contact_info'), dict):
            return False

        # Check skills is dict
        if not isinstance(data.get('skills'), dict):
            return False

        # Check arrays are arrays
        array_fields = ['work_experience', 'education', 'certifications']
        for field in array_fields:
            if field in data and not isinstance(data[field], list):
                return False

        return True

    def _validate_extracted_data(self, data: Dict[str, Any]) -> None:
        """
        Validate the extracted data structure.

        Args:
            data (Dict[str, Any]): Extracted data

        Raises:
            LLMExtractionError: If data is invalid
        """
        required_top_level_keys = [
            'contact_info', 'work_experience', 'education', 'skills'
        ]

        for key in required_top_level_keys:
            if key not in data:
                self.logger.warning(f"Missing required key: {key}")

        # Validate contact_info structure
        if 'contact_info' in data and data['contact_info']:
            contact_info = data['contact_info']
            if not isinstance(contact_info, dict):
                raise LLMExtractionError("contact_info must be an object")

        # Validate arrays
        array_fields = ['work_experience', 'education', 'certifications',
                        'projects', 'awards', 'publications', 'volunteer_work']
        for field in array_fields:
            if field in data and data[field] is not None and not isinstance(data[field], list):
                raise LLMExtractionError(f"{field} must be an array")

    def extract_resume_data(self, resume_text: str, document_id: str, filename: str) -> ResumeData:
        """
        Extract structured resume data from text using LLM.

        Args:
            resume_text (str): Raw resume text
            document_id (str): Unique document identifier
            filename (str): Original filename

        Returns:
            ResumeData: Structured resume data

        Raises:
            LLMExtractionError: If extraction fails
        """
        start_time = time.time()

        try:
            # Get extraction prompt
            prompt = self._get_extraction_prompt(resume_text)

            # Call appropriate LLM with retry logic
            extracted_data = None
            max_retries = 1

            for attempt in range(max_retries):
                try:
                    if self.provider == 'openai':
                        response = self._call_openai(prompt)
                    elif self.provider == 'anthropic':
                        response = self._call_anthropic(prompt)
                    elif self.provider == 'ollama':
                        response = self._call_ollama(prompt)
                    else:
                        raise LLMExtractionError(f"Unsupported provider: {self.provider}")

                    # Parse JSON response
                    extracted_data = self._extract_json_from_response(response)

                    # Validate that we have basic required structure
                    if self._validate_basic_structure(extracted_data):
                        break
                    else:
                        self.logger.warning(f"Attempt {attempt + 1}: Invalid structure, retrying...")

                except Exception as e:
                    self.logger.warning(f"Attempt {attempt + 1} failed: {str(e)}")
                    if attempt == max_retries - 1:
                        raise

            if extracted_data is None:
                raise LLMExtractionError("Failed to extract valid data after all retries")

            # Validate structure
            self._validate_extracted_data(extracted_data)

            # Sanitize data to ensure proper array formats
            extracted_data = self._sanitize_extracted_data(extracted_data)

            # Convert to ResumeData model
            resume_data = self._convert_to_resume_data(
                extracted_data, document_id, filename, resume_text
            )

            processing_time = time.time() - start_time
            self.logger.info(f"Resume extraction completed in {processing_time:.2f} seconds")

            return resume_data

        except Exception as e:
            self.logger.error(f"Resume extraction failed: {str(e)}")
            raise LLMExtractionError(f"Extraction failed: {str(e)}")

    def _convert_to_resume_data(self, data: Dict[str, Any], document_id: str,
                                filename: str, raw_text: str) -> ResumeData:
        """
        Convert extracted data dictionary to ResumeData model.

        Args:
            data (Dict[str, Any]): Extracted data
            document_id (str): Document ID
            filename (str): Original filename
            raw_text (str): Raw text

        Returns:
            ResumeData: Structured resume data
        """
        from pathlib import Path

        # Determine file format from filename
        file_extension = Path(filename).suffix.lower()
        file_format = 'pdf' if file_extension == '.pdf' else 'docx'

        # Extract contact info
        contact_data = data.get('contact_info', {}) or {}
        contact_info = ContactInfo(**contact_data)

        # Extract work experience - handle both array and single object
        work_exp_data = data.get('work_experience', []) or []
        if isinstance(work_exp_data, dict):
            # If work_experience is a single object, convert it to a list
            work_exp_data = [work_exp_data]
        elif not isinstance(work_exp_data, list):
            # If work_experience is neither dict nor list, create empty list
            work_exp_data = []
        work_experience = [WorkExperience(**exp) for exp in work_exp_data if exp and isinstance(exp, dict)]

        # Extract education - handle both array and single object
        edu_data = data.get('education', []) or []
        if isinstance(edu_data, dict):
            # If education is a single object, convert it to a list
            edu_data = [edu_data]
        elif not isinstance(edu_data, list):
            # If education is neither dict nor list, create empty list
            edu_data = []
        education = [Education(**edu) for edu in edu_data if edu and isinstance(edu, dict)]

        # Extract skills
        skills_data = data.get('skills', {}) or {}
        skills = Skills(**skills_data)

        # Extract certifications - handle both array and single object
        cert_data = data.get('certifications', []) or []
        if isinstance(cert_data, dict):
            # If certifications is a single object, convert it to a list
            cert_data = [cert_data]
        elif not isinstance(cert_data, list):
            # If certifications is neither dict nor list, create empty list
            cert_data = []
        certifications = [Certification(**cert)
                          for cert in cert_data if cert and isinstance(cert, dict) and cert.get('name')]

        # Create ResumeData object
        resume_data = ResumeData(
            document_id=document_id,
            filename=filename,
            file_format=file_format,
            processing_timestamp=datetime.utcnow(),
            contact_info=contact_info,
            professional_summary=data.get('professional_summary'),
            work_experience=work_experience,
            education=education,
            skills=skills,
            certifications=certifications,
            languages=data.get('languages', []) or [],
            projects=data.get('projects', []) or [],
            awards=data.get('awards', []) or [],
            publications=data.get('publications', []) or [],
            volunteer_work=data.get('volunteer_work', []) or [],
            raw_text=raw_text,
            confidence_score=self._calculate_confidence_score(data),
            processing_notes=[]
        )

        return resume_data

    def _calculate_confidence_score(self, data: Dict[str, Any]) -> float:
        """
        Calculate a confidence score based on the completeness of extracted data.

        Args:
            data (Dict[str, Any]): Extracted data

        Returns:
            float: Confidence score between 0 and 1
        """
        score = 0.0
        total_weight = 0.0

        # Weight different sections by importance
        section_weights = {
            'contact_info': 0.3,
            'work_experience': 0.3,
            'education': 0.2,
            'skills': 0.1,
            'professional_summary': 0.1
        }

        for section, weight in section_weights.items():
            total_weight += weight

            if section in data and data[section]:
                section_data = data[section]

                if section == 'contact_info':
                    # Check for essential contact fields
                    essential_fields = ['name', 'email', 'phone']
                    filled_fields = sum(1 for field in essential_fields
                                        if section_data.get(field))
                    score += weight * (filled_fields / len(essential_fields))

                elif section in ['work_experience', 'education']:
                    # Check if arrays have meaningful entries
                    if isinstance(section_data, list) and section_data:
                        # Score based on completeness of first entry
                        first_entry = section_data[0]
                        if isinstance(first_entry, dict):
                            filled_ratio = sum(1 for v in first_entry.values() if v) / len(first_entry)
                            score += weight * filled_ratio

                elif section == 'skills':
                    # Check if skills object has content
                    if isinstance(section_data, dict):
                        filled_skills = sum(1 for v in section_data.values()
                                            if v and len(v) > 0)
                        total_skills = len(section_data)
                        if total_skills > 0:
                            score += weight * (filled_skills / total_skills)

                elif section == 'professional_summary':
                    # Simple check for non-empty summary
                    if isinstance(section_data, str) and len(section_data.strip()) > 10:
                        score += weight

        return min(score, 1.0)  # Cap at 1.0


# Factory function to create LLM service
def create_llm_service(provider: str, model_name: str, api_key: str = "",
                       max_tokens: int = 2000, temperature: float = 0.1,
                       base_url: str = None) -> LLMService:
    """
    Factory function to create LLM service instance.

    Args:
        provider (str): LLM provider ('openai', 'anthropic', 'ollama')
        model_name (str): Model name
        api_key (str): API key (not needed for Ollama)
        max_tokens (int): Maximum tokens
        temperature (float): Temperature
        base_url (str): Base URL for Ollama

    Returns:
        LLMService: Configured LLM service instance
    """
    return LLMService(provider, model_name, api_key, max_tokens, temperature, base_url)
