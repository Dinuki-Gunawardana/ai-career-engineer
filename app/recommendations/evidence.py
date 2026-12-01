"""Deterministic skill evidence extraction from CandidateProfile."""

from collections.abc import Iterable
import re

from app.matching import DEFAULT_SKILL_ALIASES, collect_candidate_skills, normalize_skill, normalize_skills
from app.recommendations.models import SkillEvidence, SkillEvidenceReport
from app.schemas import CandidateProfile


def _terms_for_skill(canonical_skill: str) -> list[str]:
    terms = {canonical_skill}
    for alias, target in DEFAULT_SKILL_ALIASES.items():
        if target == canonical_skill:
            terms.add(alias)
    return sorted(terms, key=len, reverse=True)


def _text_mentions_skill(text: str, canonical_skill: str) -> bool:
    lowered = text.lower()
    for term in _terms_for_skill(canonical_skill):
        pattern = rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])"
        if re.search(pattern, lowered):
            return True
    return False


def extract_skill_evidence(
    candidate: CandidateProfile,
    target_skills: Iterable[str] | None = None,
) -> SkillEvidenceReport:
    """Extract explicit and inferred evidence from a CandidateProfile for target skills."""
    skills_to_check = (
        normalize_skills(target_skills)
        if target_skills is not None
        else collect_candidate_skills(candidate)
    )

    evidence_by_skill: dict[str, list[SkillEvidence]] = {}
    supported: list[str] = []
    unsupported: list[str] = []

    for skill in skills_to_check:
        items: list[SkillEvidence] = []

        # 1. Explicit evidence from work experience skills_used
        for exp in candidate.experience:
            label = f"{exp.role} @ {exp.company}"
            for raw_skill in exp.skills_used:
                if normalize_skill(raw_skill) == skill:
                    items.append(
                        SkillEvidence(
                            skill=skill,
                            evidence_type="explicit",
                            source_section="experience",
                            source_label=label,
                            excerpt=f"Listed '{raw_skill}' in role skills_used.",
                        )
                    )
                    break

            # Inferred evidence from role description / highlights
            prose_snippets = ([exp.description] if exp.description else []) + list(exp.highlights)
            for snippet in prose_snippets:
                if _text_mentions_skill(snippet, skill):
                    items.append(
                        SkillEvidence(
                            skill=skill,
                            evidence_type="inferred",
                            source_section="experience",
                            source_label=label,
                            excerpt=snippet,
                        )
                    )

        # 2. Explicit & inferred evidence from projects
        for project in candidate.projects:
            label = f"Project: {project.name}"
            for tech in project.technologies:
                if normalize_skill(tech) == skill:
                    items.append(
                        SkillEvidence(
                            skill=skill,
                            evidence_type="explicit",
                            source_section="projects",
                            source_label=label,
                            excerpt=f"Used '{tech}' in project technologies.",
                        )
                    )
                    break

            proj_snippets = ([project.description] if project.description else []) + list(project.highlights)
            for snippet in proj_snippets:
                if _text_mentions_skill(snippet, skill):
                    items.append(
                        SkillEvidence(
                            skill=skill,
                            evidence_type="inferred",
                            source_section="projects",
                            source_label=label,
                            excerpt=snippet,
                        )
                    )

        # 3. Explicit evidence from certifications
        for cert in candidate.certifications:
            if _text_mentions_skill(cert.name, skill):
                items.append(
                    SkillEvidence(
                        skill=skill,
                        evidence_type="explicit",
                        source_section="certifications",
                        source_label=f"Certification: {cert.name}",
                        excerpt=cert.name,
                    )
                )

        # 4. Inferred evidence from education field_of_study
        for edu in candidate.education:
            if edu.field_of_study and _text_mentions_skill(edu.field_of_study, skill):
                items.append(
                    SkillEvidence(
                        skill=skill,
                        evidence_type="inferred",
                        source_section="education",
                        source_label=f"{edu.degree} @ {edu.institution}",
                        excerpt=edu.field_of_study,
                    )
                )

        # 5. Explicit evidence from top-level skills list
        for raw_skill in candidate.skills:
            if normalize_skill(raw_skill) == skill:
                items.append(
                    SkillEvidence(
                        skill=skill,
                        evidence_type="explicit",
                        source_section="skills",
                        source_label="Candidate skills list",
                        excerpt=f"Explicitly listed '{raw_skill}'.",
                    )
                )
                break

        evidence_by_skill[skill] = items
        if items:
            supported.append(skill)
        else:
            unsupported.append(skill)

    return SkillEvidenceReport(
        evidence_by_skill=evidence_by_skill,
        supported_skills=supported,
        unsupported_skills=unsupported,
    )
