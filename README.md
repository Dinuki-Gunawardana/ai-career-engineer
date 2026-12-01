# ai-career-engineer

An incrementally built AI career engineering assistant for CV analysis, skill matching, evidence-based recommendations, RAG-backed career knowledge, and interview practice.

## Project Status

**Phase 7 (In Progress)** — Database foundation (PostgreSQL/Supabase + SQLAlchemy 2.x + Alembic) and FastAPI backend API are complete. React + Vite frontend is next.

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

3. Copy `.env.example` to `.env` and fill in your local `GEMINI_API_KEY`, `GEMINI_MODEL`, and `DATABASE_URL` (PostgreSQL / Supabase):

   ```powershell
   Copy-Item .env.example .env
   ```

4. Run database migrations:

   ```powershell
   alembic upgrade head
   ```

5. Run the FastAPI backend locally:

   ```powershell
   uvicorn app.api.main:app --reload
   ```

   Interactive Swagger UI is available at `http://127.0.0.1:8000/docs`.

6. Run tests (offline with mocked LLM & isolated DB):

   ```powershell
   python -m pytest -v
   ```

## Key API Endpoints

- `GET /api/health` — API liveness & DB config check
- `POST /api/candidates/upload` — Upload `.pdf`, `.docx`, or `.txt` CV (max 5 MB)
- `POST /api/candidates/text` — Extract `CandidateProfile` from pasted CV text
- `GET /api/candidates` / `GET /api/candidates/{id}` — List or retrieve candidate profiles
- `POST /api/jobs` — Create job from pasted description or structured `JobRequirements`
- `GET /api/jobs` / `GET /api/jobs/{id}` — List or retrieve jobs
- `POST /api/analyses` — Run skill matching & evidence-based recommendations
- `GET /api/analyses/{id}` — Retrieve saved analysis
- `POST /api/interviews` — Start interview session
- `POST /api/interviews/{id}/next-question` — Generate next tailored question
- `POST /api/interviews/{id}/answer` — Submit answer & get evaluation
- `POST /api/interviews/{id}/finish` / `GET /api/interviews/{id}` — Finish or inspect session
