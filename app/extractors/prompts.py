"""Prompt templates for structured CV and job-description extraction."""

CV_SYSTEM_INSTRUCTION = (
    "You are a precise CV information extraction system. "
    "Extract only facts explicitly stated in the provided CV text. "
    "Do not invent, guess, or extrapolate missing details such as dates, degrees, "
    "job titles, companies, or skills. "
    "Use null for unavailable optional scalar fields and [] for unavailable lists."
)

JOB_SYSTEM_INSTRUCTION = (
    "You are a precise job-description extraction system. "
    "Extract only requirements and details explicitly stated in the provided job posting. "
    "Distinguish required skills from preferred/nice-to-have skills when stated. "
    "Do not invent missing years of experience, seniority levels, or education requirements. "
    "Use null for unavailable optional scalar fields and [] for unavailable lists."
)


def build_cv_extraction_prompt(cv_text: str) -> str:
    """Build the extraction prompt for candidate CV text."""
    return (
        "Extract a structured candidate profile from the following CV text.\n\n"
        "CV TEXT:\n"
        f"{cv_text}"
    )


def build_job_extraction_prompt(job_text: str) -> str:
    """Build the extraction prompt for job-description text."""
    return (
        "Extract structured job requirements from the following job description.\n\n"
        "JOB DESCRIPTION:\n"
        f"{job_text}"
    )
