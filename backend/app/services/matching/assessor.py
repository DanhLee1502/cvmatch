"""④ Đánh giá từng yêu cầu của JD so với CV bằng LLM, rồi xác minh bằng chứng."""

import json
from dataclasses import dataclass
from datetime import date

from app.schemas.analysis import AssessmentOutput, Category, RequirementResult
from app.schemas.jd import Level, StructuredJD
from app.services.llm import client as llm
from app.services.llm.prompts import load_prompt
from app.services.matching.evidence import normalize_for_match, verify_quotes


@dataclass
class Assessment:
    requirements: list[RequirementResult]
    relevant_years: float | None
    cv_level: Level
    summary: str
    strengths: list[str]


def build_requirements(jd: StructuredJD) -> list[tuple[str, Category]]:
    items: list[tuple[str, Category]] = []
    items += [(s, "required_skill") for s in jd.required_skills]
    items += [(s, "nice_to_have") for s in jd.nice_to_have_skills]
    items += [(s, "experience") for s in jd.responsibilities]
    items += [(s, "education") for s in jd.education_requirements]
    return items


async def assess(jd: StructuredJD, cv_text: str) -> Assessment:
    reqs = build_requirements(jd)
    req_payload = json.dumps(
        [{"id": i, "category": cat, "requirement": text} for i, (text, cat) in enumerate(reqs)],
        ensure_ascii=False,
        indent=1,
    )
    context = f"Job title: {jd.title or 'n/a'}; level: {jd.level}; min years: {jd.min_years_experience}"
    output = await llm.complete_json(
        system=load_prompt("assess").replace("{today}", date.today().isoformat()),
        user=(
            f"{context}\n\n{llm.wrap_data('requirements', req_payload)}\n\n{llm.wrap_data('cv', cv_text)}\n\n"
            "Judge every requirement id against the CV."
        ),
        schema=AssessmentOutput,
        effort="medium",
    )
    return _verify(reqs, output, cv_text)


def _verify(reqs: list[tuple[str, Category]], output: AssessmentOutput, cv_text: str) -> Assessment:
    cv_norm = normalize_for_match(cv_text)
    by_id = {}
    for j in output.judgements:
        by_id.setdefault(j.id, j)

    results: list[RequirementResult] = []
    for i, (text, cat) in enumerate(reqs):
        j = by_id.get(i)
        if j is None:
            results.append(RequirementResult(requirement=text, category=cat, status="missing",
                                             note="Không tìm thấy thông tin liên quan trong CV."))
            continue
        status, note = j.status, j.note
        evidence = verify_quotes(j.evidence, cv_norm) if status != "missing" else []
        if status != "missing" and not evidence:
            # LLM khẳng định có nhưng trích dẫn không khớp CV → hạ một bậc
            status = "partial" if status == "met" else "missing"
            note = "Chưa thấy bằng chứng rõ ràng trong CV — nên thể hiện cụ thể hơn."
        results.append(RequirementResult(requirement=text, category=cat, status=status, evidence=evidence, note=note))

    return Assessment(
        requirements=results,
        relevant_years=output.relevant_years if output.relevant_years is None or output.relevant_years >= 0 else None,
        cv_level=output.cv_level,
        summary=output.summary.strip(),
        strengths=[s.strip() for s in output.strengths if s.strip()][:3],
    )
