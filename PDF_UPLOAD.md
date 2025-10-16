# 📄 PDF Resume Upload Feature

## What's New?

You can now **upload your resume PDF directly** through the web dashboard! No more manual JSON editing.

## How It Works

### 1. Upload Interface

When you first visit http://localhost:8000 (before creating a profile), you'll see:

```
┌─────────────────────────────────────────┐
│   📄 Upload Your Resume                 │
│                                         │
│   Upload your resume PDF and we'll      │
│   automatically extract your info       │
│                                         │
│   ┌─────────────────────────────────┐  │
│   │                                 │  │
│   │         📎                       │  │
│   │   Click to upload resume PDF    │  │
│   │   or drag and drop here         │  │
│   │                                 │  │
│   └─────────────────────────────────┘  │
│                                         │
│   [Upload & Parse Resume]               │
└─────────────────────────────────────────┘
```

### 2. AI Parsing

When you upload a PDF:

1. **File Upload** - PDF is uploaded to the server
2. **Text Extraction** - `pdfplumber` extracts all text from the PDF
3. **AI Parsing** - Gemini AI analyzes the text and extracts:
   - **Personal Info**: Name, email, phone, location, GitHub, LinkedIn
   - **Education**: School, degree, graduation year, GPA
   - **Skills**: All programming languages, frameworks, tools, technologies
   - **Projects**: Project names, tech stacks, achievements
   - **Experience**: Company, title, dates, accomplishments
   - **Constraints**: Preferred locations, visa status, desired roles
4. **Profile Creation** - Structured data is saved to database
5. **Upload Section Hides** - You see the job dashboard

### 3. What Gets Extracted

The AI extracts a complete profile matching this schema:

```json
{
  "name": "John Doe",
  "contacts": {
    "email": "john@example.com",
    "phone": "+1-555-0100",
    "location": "San Francisco, CA",
    "github": "github.com/johndoe",
    "linkedin": "linkedin.com/in/johndoe",
    "portfolio": "johndoe.dev"
  },
  "education": [
    {
      "school": "Stanford University",
      "degree": "BS Computer Science",
      "grad": "2026",
      "gpa": "3.9/4.0"
    }
  ],
  "skills": [
    "Python", "JavaScript", "TypeScript", "React", "Node.js",
    "PostgreSQL", "Docker", "AWS", "FastAPI", "Git"
  ],
  "projects": [
    {
      "name": "AI Code Assistant",
      "tech": ["Python", "FastAPI", "OpenAI", "React"],
      "bullets": [
        "Built VS Code extension used by 10K+ developers",
        "Reduced coding time by 40% using GPT-4 integration"
      ]
    }
  ],
  "experience": [
    {
      "company": "Google",
      "title": "Software Engineering Intern",
      "dates": "Jun 2024 - Aug 2024",
      "bullets": [
        "Developed ML pipeline processing 1M+ records/day",
        "Improved model accuracy by 15%"
      ]
    }
  ],
  "constraints": {
    "locations": ["US-remote", "San Francisco", "New York", "Seattle"],
    "visa": "US Citizen",
    "preferred_roles": [
      "Software Engineer Intern",
      "Full Stack Intern",
      "Backend Intern"
    ]
  }
}
```

## Technical Details

### Files Added/Modified

**New Files:**
- `app/core/resume_parser.py` - ResumeParser class with PDF extraction and AI parsing
- `QUICK_START.md` - Updated documentation with PDF upload instructions

**Modified Files:**
- `app/static/index.html` - Added upload UI with drag-and-drop support
- `app/api/main.py` - Added endpoints:
  - `GET /api/profile/status` - Check if profile exists
  - `POST /api/profile/upload-resume` - Upload and parse PDF
- `pyproject.toml` - Added dependencies:
  - `pypdf2>=3.0.0`
  - `pdfplumber>=0.10.0`
- `start.sh` - Made resume optional, shows upload instructions

### API Endpoints

#### `POST /api/profile/upload-resume`

Upload resume PDF and create profile.

**Request:**
```bash
curl -X POST http://localhost:8000/api/profile/upload-resume \
  -F "file=@resume.pdf"
```

**Response (Success):**
```json
{
  "message": "Resume parsed and profile created successfully",
  "name": "John Doe",
  "skills_count": 25,
  "projects_count": 5
}
```

**Response (Error):**
```json
{
  "detail": "Only PDF files are supported"
}
```

#### `GET /api/profile/status`

Check if user profile already exists.

**Response:**
```json
{
  "has_profile": true,
  "user_id": "default-user"
}
```

### UI Features

**Drag & Drop Support:**
- Drag PDF file over upload area
- Visual feedback with border color change
- Automatic file validation

**File Validation:**
- PDF format only
- 10MB size limit
- Clear error messages

**Upload States:**
- **Placeholder** - Initial state, click or drag to upload
- **File Selected** - Shows filename and size, enables upload button
- **Uploading** - Loading state with progress message
- **Success** - Green confirmation, upload section auto-hides
- **Error** - Red error message with details

**Visual Design:**
- Gradient purple/blue theme matching dashboard
- Large upload area with icon
- Color-coded states (blue=default, green=success, red=error)
- Smooth transitions and hover effects

### Gemini Prompt Engineering

The parser uses a carefully crafted prompt that:

1. **Specifies exact JSON schema** to match existing format
2. **Instructs "no markdown"** to prevent ```json blocks
3. **Handles missing data** with empty strings/arrays
4. **Extracts comprehensive skills** including tools, languages, frameworks
5. **Infers preferred roles** from projects/experience if not stated
6. **Adds sensible defaults** like "US-remote" for US candidates

### Error Handling

**PDF Extraction Errors:**
- Catches file read failures
- Validates text extraction succeeded
- Checks minimum content length

**AI Parsing Errors:**
- Strips markdown code blocks if present
- Validates JSON parsing
- Checks for required fields
- Provides clear error messages to user

**Upload Errors:**
- File type validation
- File size limits
- Temporary file cleanup
- Database transaction rollback on failure

## User Benefits

### Before (Manual JSON)
❌ Copy template file  
❌ Open in text editor  
❌ Manually type all information  
❌ Format arrays and objects correctly  
❌ Escape special characters  
❌ Save and validate JSON syntax  
⏱️ **Time: 15-30 minutes**

### After (PDF Upload)
✅ Drag and drop PDF  
✅ Click upload button  
✅ Wait 10-15 seconds  
✅ Done!  
⏱️ **Time: 2 minutes**

## Future Enhancements

Potential improvements:
- [ ] Support DOCX format
- [ ] Edit extracted data before saving
- [ ] Re-upload to update profile
- [ ] Preview extracted data
- [ ] Bulk upload multiple resumes (for teams)
- [ ] Export profile back to PDF/JSON
- [ ] Resume scoring/feedback

## Testing

Test the feature:

1. Start the system: `./start.sh`
2. Open http://localhost:8000
3. Upload a sample PDF resume
4. Check logs: `docker compose logs -f api`
5. Verify profile created: `curl http://localhost:8000/api/profile/status`
6. Dashboard should show stats and hide upload section

## Troubleshooting

**"Failed to parse resume"**
- Check Gemini API key is valid
- Verify PDF has readable text (not scanned image)
- Check API logs for details

**"File too large"**
- Resume must be < 10MB
- Try compressing the PDF

**"Only PDF files are supported"**
- Make sure file extension is `.pdf`
- Convert DOCX/DOC to PDF first

**Upload button stays disabled**
- Make sure file is selected
- Check browser console for errors
- Try refreshing the page

---

**Enjoy the easiest resume upload ever!** 🎉
