"""④ Matching: LLM đánh giá từng yêu cầu → xác minh bằng chứng → code tính điểm."""

from app.schemas.analysis import AnalysisResult, ExperienceFit, MissingSkills
from app.schemas.jd import StructuredJD
from app.services.matching import rubric_scorer
from app.services.matching.assessor import assess
from app.services.matching.injection import WARNING as INJECTION_WARNING
from app.services.matching.injection import strip_injection
from app.services.matching.keywords import keyword_coverage
from app.services.matching.presentation import score_presentation
from app.services.parsing.ats_layout import text_warnings


async def match(jd: StructuredJD, cv_text: str) -> AnalysisResult:
    cv_text, injected = strip_injection(cv_text)
    a = await assess(jd, cv_text)

    fit = ExperienceFit(
        required_years=jd.min_years_experience,
        relevant_years=a.relevant_years,
        jd_level=jd.level,
        cv_level=a.cv_level,
        level_fit=rubric_scorer.level_fit(jd.level, a.cv_level),
    )
    keywords = keyword_coverage(jd.keywords, cv_text)
    breakdown = rubric_scorer.build_breakdown(a.requirements, fit, keywords, score_presentation(cv_text))
    score = rubric_scorer.overall(breakdown)

    skills = [r for r in a.requirements if r.category in ("required_skill", "nice_to_have")]
    return AnalysisResult(
        job_title=jd.title,
        overall_score=score,
        verdict=rubric_scorer.verdict(score),
        summary=a.summary,
        breakdown=breakdown,
        requirements=a.requirements,
        matched_skills=[r.requirement for r in skills if r.status == "met"],
        missing_skills=MissingSkills(
            required=[r.requirement for r in skills if r.status == "missing" and r.category == "required_skill"],
            nice_to_have=[r.requirement for r in skills if r.status == "missing" and r.category == "nice_to_have"],
        ),
        experience_fit=fit,
        keywords=keywords,
        ats_warnings=([INJECTION_WARNING.format(n=len(injected))] if injected else []) + text_warnings(cv_text),
        soft_skills=jd.soft_skills,
    )
