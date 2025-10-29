# Resume Parser - AI-Powered Resume Extraction System

A comprehensive resume parsing system that extracts structured information from PDF and DOCX resumes using Large Language Models (LLM). Built with FastAPI backend and Streamlit UI for a complete end-to-end solution.

## 🌟 Features

- **Multi-format Support**: Parse PDF and DOCX resume files
- **AI-Powered Extraction**: Uses OpenAI GPT or Anthropic Claude for intelligent data extraction
- **Comprehensive Data Extraction**: Extracts contact info, work experience, education, skills, certifications, and more
- **REST API**: Full-featured API with automatic documentation
- **Web Interface**: User-friendly Streamlit interface
- **Data Persistence**: JSON-based storage for processed resumes
- **Structured Logging**: Comprehensive logging with file rotation
- **Error Handling**: Robust error handling with meaningful messages
- **Type Safety**: Full type hints and Pydantic validation

## 🏗️ Architecture

```
resume-parser/
├── app/                    # FastAPI backend
│   ├── api/               # API routes
│   ├── models/            # Pydantic models
│   ├── services/          # Business logic services
│   ├── config.py         # Configuration management
│   ├── logging_config.py # Logging setup
│   └── main.py           # FastAPI application
├── ui/                    # Streamlit frontend
│   └── streamlit_app.py  # Web interface
├── data/                  # Storage directory
├── uploads/               # Temporary file storage
├── logs/                  # Application logs
├── requirements.txt       # Dependencies
└── .env.example          # Environment template
```

## 🚀 Quick Start

### 1. Clone and Setup

```bash
# Clone the repository (if from git)
git clone <repository-url>
cd resume-parser

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your settings
nano .env
```

**Required Configuration:**
- Set your LLM API key (OpenAI or Anthropic)
- Choose your LLM provider and model
- Configure server settings

**Example .env:**
```env
# LLM Configuration
OPENAI_API_KEY=your_openai_api_key_here
LLM_PROVIDER=openai
MODEL_NAME=gpt-3.5-turbo

# Server Configuration
SERVER_HOST=127.0.0.1
SERVER_PORT=8000

# File Upload
MAX_FILE_SIZE_MB=10
ALLOWED_EXTENSIONS=pdf,docx
```

### 3. Run the Applications

**Terminal 1 - Start FastAPI Backend:**
```bash
# From project root
python -m app.main

# Or using uvicorn directly
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 - Start Streamlit UI:**
```bash
# From project root
streamlit run ui/streamlit_app.py

# Or specify port
streamlit run ui/streamlit_app.py --server.port 8501
```

### 4. Access the Applications

- **Streamlit UI**: http://localhost:8501
- **FastAPI Docs**: http://localhost:8000/docs
- **API Health**: http://localhost:8000/health

## 📋 API Usage

### Upload Resume
```bash
curl -X POST "http://localhost:8000/api/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@your_resume.pdf"
```

### Get Resume Data
```bash
curl -X GET "http://localhost:8000/api/resume/{document_id}" \
  -H "accept: application/json"
```

### List All Resumes
```bash
curl -X GET "http://localhost:8000/api/resumes" \
  -H "accept: application/json"
```

## 🎯 Extracted Information

The system extracts comprehensive information including:

### Contact Information
- Full name, email, phone number
- Location/address
- LinkedIn, GitHub, personal website URLs

### Professional Summary
- Objective or summary statements
- Career highlights

### Work Experience
- Company names and job titles
- Employment dates and duration
- Job locations
- Detailed responsibilities and achievements
- Technologies and tools used

### Education
- Institution names and locations
- Degrees and fields of study
- Graduation dates and GPAs
- Academic achievements

### Skills
- Technical skills and programming languages
- Frameworks and libraries
- Tools and software
- Databases
- Soft skills
- Spoken languages

### Additional Information
- Professional certifications
- Projects with descriptions and technologies
- Awards and honors
- Publications
- Volunteer work

## ⚙️ Configuration Options

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `OPENAI_API_KEY` | OpenAI API key | - | Yes (if using OpenAI) |
| `ANTHROPIC_API_KEY` | Anthropic API key | - | Yes (if using Anthropic) |
| `LLM_PROVIDER` | LLM provider (openai/anthropic) | openai | Yes |
| `MODEL_NAME` | Model name | gpt-3.5-turbo | Yes |
| `SERVER_HOST` | Server host | 127.0.0.1 | No |
| `SERVER_PORT` | Server port | 8000 | No |
| `MAX_FILE_SIZE_MB` | Maximum file size in MB | 10 | No |
| `LOG_LEVEL` | Logging level | INFO | No |

### Supported Models

**OpenAI:**
- gpt-3.5-turbo (recommended for cost efficiency)
- gpt-4 (better accuracy, higher cost)
- gpt-4-turbo

**Anthropic:**
- claude-3-sonnet-20240229
- claude-3-opus-20240229
- claude-3-haiku-20240307

## 🔧 Development

### Project Structure
```
app/
├── api/                   # FastAPI routes and endpoints
├── models/               # Pydantic data models
├── services/             # Business logic
│   ├── document_processor.py  # PDF/DOCX text extraction
│   ├── llm_service.py         # LLM integration
│   └── storage_service.py     # Data persistence
├── config.py             # Configuration management
├── logging_config.py     # Logging setup
└── main.py              # Application entry point
```

### Adding New Features

1. **New Data Fields**: Update `ResumeData` model in `app/models/__init__.py`
2. **LLM Providers**: Extend `LLMService` in `app/services/llm_service.py`
3. **File Formats**: Add support in `DocumentProcessor`
4. **API Endpoints**: Add routes in `app/api/routes.py`

### Testing

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest tests/

# Run with coverage
pytest --cov=app tests/
```

## 📊 Performance

### Typical Processing Times
- **PDF Resume (1-2 pages)**: 10-30 seconds
- **DOCX Resume (1-2 pages)**: 5-20 seconds
- **Complex Layouts**: 20-45 seconds

### Factors Affecting Performance
- LLM provider and model choice
- Document complexity and length
- Network latency to LLM API
- File format (DOCX generally faster than PDF)

## 🛡️ Security Considerations

### API Keys
- Never commit API keys to version control
- Use environment variables or secure vaults
- Rotate API keys regularly

### File Upload Security
- File size limits enforced
- File type validation
- Temporary file cleanup
- Input sanitization

### Data Privacy
- Processed resumes stored locally
- Raw text temporarily sent to LLM providers
- Consider data retention policies

## 🚨 Troubleshooting

### Common Issues

**1. API Not Starting**
```bash
# Check if port is in use
netstat -an | grep 8000

# Try different port
SERVER_PORT=8001 python -m app.main
```

**2. LLM API Errors**
```bash
# Check API key
echo $OPENAI_API_KEY

# Test API connectivity
curl -H "Authorization: Bearer $OPENAI_API_KEY" \
  https://api.openai.com/v1/models
```

**3. Document Processing Fails**
- Ensure PDF is not password protected
- Check file is not corrupted
- Verify file format is supported

**4. Streamlit Connection Error**
- Ensure FastAPI is running on correct port
- Check firewall settings
- Verify API_BASE_URL in streamlit_app.py

### Logs
Check application logs for detailed error information:
```bash
tail -f logs/app.log
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make changes with tests
4. Submit a pull request

### Code Style
- Follow PEP 8
- Use type hints
- Add docstrings
- Write tests for new features

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- OpenAI and Anthropic for LLM APIs
- FastAPI team for the excellent framework
- Streamlit team for the UI framework
- Contributors to PDF and DOCX processing libraries

## 📞 Support

For support and questions:
1. Check the troubleshooting section
2. Review API documentation at `/docs`
3. Check application logs
4. Open an issue on GitHub

---

**Happy Resume Parsing! 🎉**