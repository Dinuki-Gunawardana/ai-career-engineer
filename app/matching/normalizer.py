"""Deterministic skill normalization utilities."""

from collections.abc import Iterable, Mapping
import re

from app.schemas import CandidateProfile

_WHITESPACE_RE = re.compile(r"\s+")

DEFAULT_SKILL_ALIASES: dict[str, str] = {
    # Languages
    "py": "python",
    "python3": "python",
    "python 3": "python",
    "js": "javascript",
    "ecmascript": "javascript",
    "ts": "typescript",
    "cpp": "c++",
    "c plus plus": "c++",
    "csharp": "c#",
    "c sharp": "c#",
    "golang": "go",
    # Frameworks & libraries
    "fast api": "fastapi",
    "pydantic v2": "pydantic",
    "reactjs": "react",
    "react.js": "react",
    "react js": "react",
    "nextjs": "next.js",
    "next js": "next.js",
    "nodejs": "node.js",
    "node js": "node.js",
    "sklearn": "scikit-learn",
    "scikit learn": "scikit-learn",
    # Databases & storage
    "postgres": "postgresql",
    "postgre sql": "postgresql",
    "mssql": "sql server",
    "mongo": "mongodb",
    # Cloud & DevOps
    "amazon web services": "aws",
    "google cloud": "gcp",
    "google cloud platform": "gcp",
    "azure cloud": "azure",
    "k8s": "kubernetes",
    "tf": "terraform",
    "docker compose": "docker-compose",
    "ci cd": "ci/cd",
    "cicd": "ci/cd",
    "github action": "github actions",
    # APIs & AI concepts
    "rest": "rest api",
    "restful": "rest api",
    "restful api": "rest api",
    "restful apis": "rest api",
    "rest apis": "rest api",
    "ml": "machine learning",
    "nlp": "natural language processing",
    "llms": "llm",
    "large language model": "llm",
    "large language models": "llm",
}


def normalize_skill(
    skill: str,
    *,
    custom_aliases: Mapping[str, str] | None = None,
) -> str:
    """Normalize a single skill string into a canonical lowercase identifier."""
    cleaned = _WHITESPACE_RE.sub(" ", skill.strip().lower())
    if not cleaned:
        return ""

    if custom_aliases:
        normalized_custom = {
            _WHITESPACE_RE.sub(" ", k.strip().lower()): _WHITESPACE_RE.sub(" ", v.strip().lower())
            for k, v in custom_aliases.items()
        }
        if cleaned in normalized_custom:
            return normalized_custom[cleaned]

    return DEFAULT_SKILL_ALIASES.get(cleaned, cleaned)


def normalize_skills(
    skills: Iterable[str],
    *,
    custom_aliases: Mapping[str, str] | None = None,
) -> list[str]:
    """Normalize and deduplicate an iterable of skills while preserving order."""
    seen: set[str] = set()
    result: list[str] = []
    for raw in skills:
        canonical = normalize_skill(raw, custom_aliases=custom_aliases)
        if canonical and canonical not in seen:
            seen.add(canonical)
            result.append(canonical)
    return result


def collect_candidate_skills(
    profile: CandidateProfile,
    *,
    custom_aliases: Mapping[str, str] | None = None,
) -> list[str]:
    """Collect and normalize candidate skills from skills, work experience, and projects."""
    raw_skills: list[str] = list(profile.skills)
    for exp in profile.experience:
        raw_skills.extend(exp.skills_used)
    for project in profile.projects:
        raw_skills.extend(project.technologies)

    return normalize_skills(raw_skills, custom_aliases=custom_aliases)
