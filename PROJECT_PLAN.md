# AI Career Engineer — Project Plan

> Single source of truth for the project's scope, architecture, development phases, and engineering workflow.

---

## 1. Project Overview

- **Project Name**: AI Career Engineer
- **Purpose**: An incrementally built career engineering system that analyzes candidate CVs against target job descriptions to evaluate fit, identify skill gaps, and provide evidence-based recommendations.
- **Target Users**: Job seekers, software/AI engineers, and career coaches or reviewers evaluating candidate-to-role alignment.
- **Core Problem Being Solved**: Manually comparing unstructured CVs against job descriptions is time-consuming, inconsistent, and often misses nuanced skill matches or concrete evidence behind fit assessments. AI Career Engineer structures both inputs, applies deterministic matching alongside semantic interpretation, and produces transparent, evidence-backed guidance.

---

## 2. MVP Goal

Deliver a focused, end-to-end core pipeline for the first usable version:

```text
CV + Job Description → Structured Extraction → Skill Matching → Skill Gaps → Evidence-Based Recommendations
```

Specifically, the MVP will:
1. Accept a candidate CV and a target job description.
2. Extract structured representations (`CandidateProfile` and `JobRequirements`).
3. Normalize and match candidate skills against job requirements.
4. Identify missing or weak skills (skill gaps).
5. Generate clear, evidence-based recommendations grounded in the candidate's actual experience.

---

## 3. Core Architecture

The system is designed as a layered pipeline where each stage has a clear responsibility:

```text
User Input
  → Document Parsing
  → Structured Data (Pydantic schemas)
  → Skill Normalization
  → Matching / Scoring
  → Recommendations
  → Future RAG / Agent Layers
  → API / UI
```

- **MVP Layers**: Document Parsing, Structured Data, Skill Normalization, Matching/Scoring, and Recommendations.
- **Post-MVP Layers**: Embeddings/RAG, Tool-Using Interview Agent, and API/Frontend/Database persistence.

---

## 4. Planned Technology Stack

| Layer | Planned Technology |
| --- | --- |
| Language | Python |
| Data Validation & Schemas | Pydantic |
| PDF Parsing | PyMuPDF |
| DOCX Parsing | python-docx |
| Matching / ML Utilities | scikit-learn |
| Backend API | FastAPI |
| Database & Vector Store | PostgreSQL + pgvector |
| LLM Integration | LLM API |
| Testing | pytest |
| Containerization | Docker |
| CI/CD | GitHub Actions |
| Frontend | To be decided later |

*Note: Only minimal foundational dependencies (`pydantic`, `python-dotenv`, `pytest`) are installed in Phase 0. Additional dependencies will be added only in the phase that requires them.*

---

## 5. Development Phases

### Phase 0 — Repository & Engineering Foundation
- **Status**: `COMPLETE`
- GitHub repository (`ai-career-engineer`)
- `main` branch
- Feature branch workflow
- Pull requests
- GitHub Actions CI (`python -m pytest` on Python 3.14)
- Initial smoke test (`tests/test_project_setup.py`)
- `main` branch protection

### Phase 1 — Candidate & Job Profile Foundation
- **Status**: `COMPLETE`
- `CandidateProfile` schema
- `JobRequirements` schema
- Schema validation
- Unit tests

### Phase 2 — Document Parsing & Structured Extraction
- **Status**: `COMPLETE` (mocked extraction tests passing; live Gemini extraction pending service availability)
- Parse CV and job description inputs (PDF, DOCX, TXT) and extract structured `CandidateProfile` and `JobRequirements` profiles.

### Phase 3 — Skill Normalization & Matching
- **Status**: `COMPLETE`
- Normalize skill representations (casing, whitespace, aliases/synonyms) and perform deterministic matching and explainable weighted scoring between `CandidateProfile` and `JobRequirements`.

### Phase 4 — Evidence Extraction & Recommendations
- **Status**: `COMPLETE` (MVP core pipeline complete; live Gemini verification pending service availability)
- Extract explicit and inferred supporting evidence for matched skills, surface skill gaps, and produce evidence-based recommendations.

### Phase 5 — Embeddings & RAG
- **Status**: `COMPLETE` (modular embeddings, local vector store, knowledge ingestion, retriever, and RAG pipeline with mocked tests)
- Add vector embeddings (`GeminiEmbeddingProvider` via `EmbeddingProvider` interface), local `InMemoryVectorStore` with JSON persistence, knowledge ingestion, and grounded RAG answer generation.

### Phase 6 — Tool-Using Interview Agent
- **Status**: `COMPLETE` (session lifecycle, allow-listed tool registry, question generation, and evidence-aware answer evaluation with mocked tests)
- Add an interview agent using `match_candidate_skills`, `extract_skill_evidence`, and `retrieve_career_knowledge` tools.

### Phase 7 — API, Frontend & Database
- **Status**: `NEXT`
- Expose the system through FastAPI, persistent PostgreSQL storage, and a frontend UI.

### Phase 8 — Testing, Docker, CI/CD & Deployment
- **Status**: `PLANNED`
- Harden end-to-end testing, containerize with Docker, and finalize CI/CD deployment workflows.

---

## 6. Engineering Principles

- Use deterministic Python logic for exact matching and scoring where appropriate.
- Use LLMs for unstructured extraction and semantic interpretation.
- Build incrementally, one phase at a time.
- Test each meaningful component before moving forward.
- Avoid premature complexity or installing unused dependencies early.
- Keep secrets out of Git (`.env` is gitignored; `.env.example` contains placeholders only).
- Every meaningful feature goes through a feature branch and pull request.
- `main` remains the stable branch.

---

## 7. Git Workflow

All changes follow a strict branch-and-PR workflow:

```text
main → feature branch → implementation → tests → commit → push → PR → CI → review → merge
```

---

## 8. Current Status

- **Completed**: Phase 0 (Repository & Engineering Foundation), Phase 1 (Candidate & Job Profile Foundation), Phase 2 (Document Parsing & Structured Extraction — mocked tests complete, live Gemini extraction pending HTTP 503 recovery), Phase 3 (Skill Normalization & Matching), Phase 4 (Evidence Extraction & Recommendations), Phase 5 (Embeddings & RAG — mocked tests complete), and Phase 6 (Tool-Using Interview Agent — mocked tests complete).
- **Next Task**: Phase 7 (API, Frontend & Database).

---

## 9. Future Features

The following capabilities are intentionally deferred beyond the MVP so scope remains focused:

- Embeddings and RAG-based semantic retrieval (Phase 5)
- Tool-using interview preparation agent (Phase 6)
- FastAPI service, PostgreSQL persistence, and frontend interface (Phase 7)
- Docker packaging and production deployment pipeline (Phase 8)
