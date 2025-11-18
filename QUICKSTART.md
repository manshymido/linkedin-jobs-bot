# Quick Start Guide

## Prerequisites Checklist

- [ ] Python 3.8+ installed
- [ ] PostgreSQL installed and running
- [ ] Google Gemini API key obtained
- [ ] Chrome browser installed
- [ ] Base resume PDF ready

## Setup Steps

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Create PostgreSQL database**:
```sql
CREATE DATABASE job_search_db;
```

3. **Configure environment**:
   - Copy `config/env.example` to `config/.env`
   - Fill in all required values (see README.md for details)

4. **Place your resume**:
   - Save your base resume PDF as `data/base_resume.pdf`

5. **Run the tool**:
```bash
python main.py
```

## First Run Tips

1. **Test with auto_submit disabled**: Set `auto_submit: false` in `config/config.yaml` to review generated resumes first
2. **Run with headless disabled**: Set `headless: false` to see what the browser is doing
3. **Start with small search**: Use `max_pages: 1` for initial testing
4. **Check logs**: Monitor `logs/job_search.log` for detailed information

## Common Issues

- **ChromeDriver errors**: The tool auto-downloads drivers, but ensure you have internet connectivity
- **LinkedIn login**: May require CAPTCHA - run with `headless: false` to complete manually
- **Database connection**: Verify PostgreSQL is running and credentials are correct
- **File paths**: Ensure all paths in config are relative to project root

## Next Steps

- Review generated resumes in `generated/resumes/`
- Check application status in PostgreSQL database
- Adjust search keywords and location in config
- Monitor logs for any errors

