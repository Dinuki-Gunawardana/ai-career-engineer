"""Database configuration, ORM models, session helpers, and repositories."""

from app.db.config import (
    DatabaseConfig,
    is_remote_postgres_url,
    load_database_config,
    normalize_database_url,
    uses_supabase_transaction_pooler,
)
from app.db.exceptions import (
    DatabaseConfigurationError,
    DatabaseError,
    RecordNotFoundError,
)
from app.db.models import (
    AnalysisRecord,
    Base,
    CandidateRecord,
    InterviewSessionRecord,
    JobRecord,
)
from app.db.repositories import (
    get_analysis,
    get_candidate,
    get_interview_session,
    get_job,
    list_candidates,
    list_jobs,
    save_analysis,
    save_candidate,
    save_interview_session,
    save_job,
    update_interview_session,
)
from app.db.session import (
    build_connect_args,
    create_db_engine,
    create_session_factory,
    iter_db_session,
)

__all__ = [
    "AnalysisRecord",
    "Base",
    "CandidateRecord",
    "DatabaseConfig",
    "DatabaseConfigurationError",
    "DatabaseError",
    "InterviewSessionRecord",
    "JobRecord",
    "RecordNotFoundError",
    "build_connect_args",
    "create_db_engine",
    "create_session_factory",
    "get_analysis",
    "get_candidate",
    "get_interview_session",
    "get_job",
    "is_remote_postgres_url",
    "iter_db_session",
    "list_candidates",
    "list_jobs",
    "load_database_config",
    "normalize_database_url",
    "save_analysis",
    "save_candidate",
    "save_interview_session",
    "save_job",
    "update_interview_session",
    "uses_supabase_transaction_pooler",
]
