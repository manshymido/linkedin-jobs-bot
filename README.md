# Job Search Automation Tool

A production-quality, AI-powered job search automation tool that generates ATS-safe resumes and cover letters using Google Gemini, scrapes LinkedIn job listings, and automatically submits applications using Selenium automation.

## Features

- **AI-Powered Resume Generation**: Uses Google Gemini to generate ATS-safe, tailored resumes from your base resume
- **Cover Letter Generation**: Automatically creates personalized cover letters for each application
- **LinkedIn Job Scraping**: Automatically discovers job listings from LinkedIn
- **Multi-Portal Support**: Handles Workday, Greenhouse, Lever, Taleo, and generic application portals
- **LLM-Assisted Form Detection**: Uses Gemini AI to intelligently detect and fill form fields
- **PostgreSQL Tracking**: Tracks all jobs and applications in a PostgreSQL database
- **Robust Error Handling**: Comprehensive logging, retries, and fallback mechanisms
- **Document Export**: Generates both DOCX and PDF versions of resumes and cover letters

## Architecture

```
project/
├── config/              # Configuration files
├── src/
│   ├── resume_generator/    # Gemini-powered resume/cover letter generation
│   ├── job_scraper/         # LinkedIn job discovery
│   ├── automation/          # Selenium application submission
│   ├── database/            # PostgreSQL models and operations
│   └── utils/               # Logging, retries, config management
├── generated/           # Output files (resumes, cover letters)
├── data/                # Input files (base resume PDF)
├── logs/                # Application logs
└── main.py              # Entry point
```

## Prerequisites

- Python 3.8 or higher
- PostgreSQL database
- Google Gemini API key ([Get one here](https://makersuite.google.com/app/apikey))
- Chrome browser (for Selenium)
- LinkedIn account credentials

## Installation

1. **Clone or download this repository**

2. **Create a virtual environment** (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
```

4. **Set up PostgreSQL database**:
```sql
CREATE DATABASE job_search_db;
```

5. **Configure environment variables**:
   - Copy `config/env.example` to `config/.env`
   - Fill in your actual values:
     - `GEMINI_API_KEY`: Your Google Gemini API key
     - `DB_PASSWORD`: PostgreSQL password
     - `CONTACT_NAME`, `CONTACT_EMAIL`, `CONTACT_PHONE`: Your contact information
     - `LINKEDIN_EMAIL`, `LINKEDIN_PASSWORD`: LinkedIn credentials

6. **Place your base resume PDF** in the `data/` directory:
   - File should be named `base_resume.pdf` (or update the path in `config/config.yaml`)

## Configuration

The main configuration file is `config/config.yaml`. Key settings:

### Gemini API
```yaml
gemini:
  api_key: ${GEMINI_API_KEY}
  model: gemini-pro
  temperature: 0.7
```

### Database
```yaml
database:
  host: localhost
  port: 5432
  name: job_search_db
  user: postgres
  password: ${DB_PASSWORD}
```

### Selenium
```yaml
selenium:
  headless: true  # Set to false to see browser actions
  implicit_wait: 10
  page_load_timeout: 30
```

### LinkedIn Search
```yaml
linkedin:
  search_keywords: "Software Engineer"
  search_location: "United States"
  max_pages: 5
```

### Application Settings
```yaml
application:
  auto_submit: true  # Set to false to only generate resumes/cover letters
  retry_failed: true
  max_retries: 3
  delay_between_applications: 5  # Seconds between submissions
```

## Usage

### Basic Usage

Run the complete workflow (scrape jobs, generate resumes/cover letters, submit applications):

```bash
python main.py
```

### Programmatic Usage

```python
from main import JobSearchAutomation

# Initialize automation
automation = JobSearchAutomation()

# Scrape LinkedIn jobs
automation.scrape_linkedin_jobs(keywords="Python Developer", location="Remote")

# Process jobs (generate resumes, cover letters, submit)
automation.process_jobs(auto_submit=True)

# Retry failed applications
automation.retry_failed_applications()

# Cleanup
automation.cleanup()
```

### Workflow Steps

1. **Scrape Jobs**: Searches LinkedIn for jobs matching your criteria
2. **Generate Resumes**: Creates ATS-optimized resumes tailored to each job
3. **Generate Cover Letters**: Creates personalized cover letters
4. **Submit Applications**: Automatically fills and submits application forms
5. **Track Results**: All activities are logged to PostgreSQL

## Portal Handlers

The tool includes specialized handlers for common ATS portals:

- **Workday**: Handles Workday application portals
- **Greenhouse**: Handles Greenhouse application portals
- **Lever**: Handles Lever application portals
- **Taleo**: Handles Taleo application portals
- **Generic**: Uses AI form detection for unknown portals

## Database Schema

### Job Listings
- `id`: Primary key
- `title`: Job title
- `company`: Company name
- `description`: Full job description
- `url`: Job posting URL
- `location`: Job location
- `portal_type`: Type of application portal
- `status`: Current status (discovered, processing, submitted, etc.)

### Applications
- `id`: Primary key
- `job_id`: Foreign key to job listing
- `resume_path`: Path to generated resume
- `cover_letter_path`: Path to generated cover letter
- `status`: Application status (pending, submitted, failed, etc.)
- `submitted_at`: Timestamp of submission
- `error_message`: Error message if submission failed
- `retry_count`: Number of retry attempts

## Logging

Logs are written to:
- Console output (INFO level and above)
- File: `logs/job_search.log` (rotating, max 10MB, 5 backups)

Log levels can be configured in `config/config.yaml`:
```yaml
logging:
  level: INFO  # DEBUG, INFO, WARNING, ERROR, CRITICAL
```

## Error Handling

The tool includes robust error handling:

- **Retry Logic**: Automatic retries with exponential backoff for API calls and Selenium operations
- **Graceful Degradation**: Continues processing other jobs if one fails
- **Comprehensive Logging**: All errors are logged with context
- **Database Tracking**: Failed applications are tracked and can be retried

## Troubleshooting

### ChromeDriver Issues
If you encounter ChromeDriver errors, the tool uses `webdriver-manager` to automatically download the correct driver version. Ensure you have internet connectivity.

### LinkedIn Login Issues
- Ensure your LinkedIn credentials are correct
- LinkedIn may require CAPTCHA verification - run with `headless: false` to complete manually
- Consider adding delays if LinkedIn rate-limits your requests

### Form Detection Issues
- Some complex forms may require manual intervention
- Run with `headless: false` to see what the browser is doing
- Check logs for detailed error messages

### Database Connection Issues
- Verify PostgreSQL is running
- Check database credentials in `.env` file
- Ensure database exists: `CREATE DATABASE job_search_db;`

## Best Practices

1. **Test First**: Run with `auto_submit: false` initially to review generated resumes
2. **Monitor Logs**: Check `logs/job_search.log` for detailed execution information
3. **Review Applications**: Periodically check the database to review submitted applications
4. **Update Base Resume**: Keep your base resume PDF up-to-date
5. **Rate Limiting**: Be respectful of LinkedIn's rate limits - adjust delays as needed

## Security Notes

- **Never commit `.env` file**: It contains sensitive credentials
- **Use environment variables**: Store sensitive data in `.env`, not in `config.yaml`
- **Secure your database**: Use strong passwords and restrict access
- **API Keys**: Keep your Gemini API key secure

## Limitations

- LinkedIn scraping may be rate-limited or blocked if used excessively
- Some application portals may have CAPTCHA or other anti-bot measures
- Complex multi-step forms may require manual intervention
- PDF conversion requires `docx2pdf` which may need additional system dependencies

## Contributing

This is a personal-use tool, but improvements are welcome:

1. Test thoroughly before submitting changes
2. Follow the existing code structure
3. Add logging for new features
4. Update documentation as needed

## License

This tool is provided as-is for personal use. Use responsibly and in accordance with LinkedIn's Terms of Service and applicable laws.

## Support

For issues or questions:
1. Check the logs in `logs/job_search.log`
2. Review error messages in the console
3. Verify configuration in `config/config.yaml` and `.env`

## Future Enhancements

Potential improvements:
- Support for additional job boards (Indeed, Glassdoor, etc.)
- Email notification system for application status
- Web dashboard for viewing applications
- Resume versioning and A/B testing
- Integration with calendar for interview scheduling

