# ai-career-engineer

An incrementally built AI career engineering assistant for CV analysis, skill matching, evidence-based recommendations, RAG-backed career knowledge, and interview practice.

## Project Status

**Phase 7 Complete** — PostgreSQL (Supabase) + SQLAlchemy 2.x + Alembic database layer, FastAPI backend API, and React + Vite TypeScript frontend are implemented. Phase 8 (Testing, Docker, CI/CD & Deployment) is next.

## Local Development Workflow

### 1. Backend Setup (FastAPI + PostgreSQL)

1. Create and activate the Python virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install Python dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and set your local `GEMINI_API_KEY`, `GEMINI_MODEL`, and `DATABASE_URL` (PostgreSQL / Supabase):

   ```powershell
   Copy-Item .env.example .env
   ```

4. Run database migrations:

   ```powershell
   alembic upgrade head
   ```

5. Start the FastAPI backend:

   ```powershell
   uvicorn app.api.main:app --reload
   ```

   Swagger UI is available at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup (React + Vite + TypeScript)

1. Navigate to `frontend/`, copy `frontend/.env.example` to `frontend/.env` if needed, and install dependencies:

   ```powershell
   cd frontend
   Copy-Item .env.example .env
   npm install
   ```

2. Start the Vite development server:

   ```powershell
   npm run dev
   ```

3. Open `http://localhost:5173` in your browser.

### 3. Running Tests & Builds

- Backend tests (offline with mocked LLM & isolated DB):

  ```powershell
  python -m pytest -v
  ```

- Frontend TypeScript check & production build:

  ```powershell
  cd frontend
  npm run build
  ```
