# ai-career-engineer

An incrementally built AI career engineering assistant for CV analysis and job matching.

## Project Status

**Phase 0 — Initial Project & Environment Setup** (no AI features implemented yet).

## Project Structure

```text
ai-career-engineer/
├── app/
│   └── __init__.py
├── tests/
├── data/
│   ├── sample_cvs/
│   └── sample_jobs/
├── docs/
├── .gitignore
├── .env.example
├── README.md
└── requirements.txt
```

## Local Setup

1. Create and activate the virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` when environment variables are needed:

   ```powershell
   Copy-Item .env.example .env
   ```

4. Run tests:

   ```powershell
   pytest
   ```
