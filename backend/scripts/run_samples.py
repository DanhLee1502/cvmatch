"""Chạy bộ mẫu CV–JD (docs/samples/cases.json) với AI THẬT (Gemini hoặc Claude, theo LLM_PROVIDER) và kiểm tra kết quả.

Cách chạy (trong thư mục backend, cần GEMINI_API_KEY hoặc ANTHROPIC_API_KEY trong backend/.env):
    .venv\\Scripts\\python scripts\\run_samples.py                 # tất cả: phân tích + gợi ý + xếp hạng
    .venv\\Scripts\\python scripts\\run_samples.py --only backend_strong --no-suggest
    .venv\\Scripts\\python scripts\\run_samples.py --model claude-sonnet-5-5   # thử model rẻ hơn

Kết quả: in bảng tóm tắt và ghi báo cáo vào docs/samples/results/<thời gian>.md (+ .json dữ liệu thô).
Mã thoát: 0 = mọi kiểm tra đạt, 1 = có kiểm tra không đạt, 2 = thiếu API key.
Lưu ý: mỗi lần chạy tốn phí API (khoảng 6 lượt phân tích + 6 lượt gợi ý + 5 CV xếp hạng).
"""

import argparse
import asyncio
import json
import os
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.pipeline.analyze_pipeline import run_analysis  # noqa: E402
from app.schemas.analysis import AnalysisResult  # noqa: E402
from app.schemas.ranking import CandidateInput  # noqa: E402
from types import SimpleNamespace  # noqa: E402

from app.services.llm import client as llm  # noqa: E402
from app.services.llm import gemini  # noqa: E402
from app.services.ranking import rank_candidates  # noqa: E402
from app.services.suggestion import suggester  # noqa: E402

SAMPLES_DIR = BACKEND_DIR.parent / "docs" / "samples"


# ---------- Đếm token ----------

@dataclass
class Usage:
    calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    by_model: dict[str, list[int]] = field(default_factory=dict)

    def add(self, model: str, usage) -> None:
        if usage is None:
            return
        i, o = getattr(usage, "input_tokens", 0) or 0, getattr(usage, "output_tokens", 0) or 0
        self.calls += 1
        self.input_tokens += i
        self.output_tokens += o
        m = self.by_model.setdefault(model, [0, 0, 0])
        m[0] += 1
        m[1] += i
        m[2] += o


USAGE = Usage()


def track_usage() -> None:
    """Bọc hàm gọi API của nhà cung cấp đang dùng để cộng dồn token của mọi lượt gọi."""
    if llm.provider() == "gemini":
        from app.services.llm import gemini

        models = gemini.get_client().aio.models
        original_gen = models.generate_content

        async def generate_content(*args, **kwargs):
            resp = await original_gen(*args, **kwargs)
            u = getattr(resp, "usage_metadata", None)
            if u is not None:
                USAGE.add(kwargs.get("model", "?"), SimpleNamespace(
                    input_tokens=u.prompt_token_count or 0,
                    output_tokens=(u.candidates_token_count or 0) + (u.thoughts_token_count or 0)))
            return resp

        models.generate_content = generate_content
        return

    if llm.provider() == "groq":
        from app.services.llm import openai_compat

        completions = openai_compat.get_client().chat.completions
        original_create = completions.create

        async def create(*args, **kwargs):
            resp = await original_create(*args, **kwargs)
            u = getattr(resp, "usage", None)
            if u is not None:
                USAGE.add(kwargs.get("model", "?"), SimpleNamespace(
                    input_tokens=u.prompt_tokens or 0, output_tokens=u.completion_tokens or 0))
            return resp

        completions.create = create
        return

    messages = llm.get_client().beta.messages
    original = messages.parse

    async def parse(*args, **kwargs):
        resp = await original(*args, **kwargs)
        USAGE.add(getattr(resp, "model", kwargs.get("model", "?")), getattr(resp, "usage", None))
        return resp

    messages.parse = parse


# ---------- Kiểm tra ----------

@dataclass
class Check:
    name: str
    ok: bool
    detail: str = ""


def find_requirement(result: AnalysisResult, term: str):
    t = term.casefold()
    return [r for r in result.requirements if t in r.requirement.casefold()]


def check_case(case: dict, result: AnalysisResult) -> list[Check]:
    lo, hi = case["score_range"]
    checks = [Check(f"điểm trong [{lo}, {hi}]", lo <= result.overall_score <= hi, f"được {result.overall_score}")]
    for term in case.get("expect_met", []):
        reqs = find_requirement(result, term)
        statuses = sorted({r.status for r in reqs})
        checks.append(Check(f"'{term}' đáp ứng", any(r.status == "met" for r in reqs),
                            ", ".join(statuses) if reqs else "không thấy yêu cầu này trong JD đã cấu trúc"))
    for term in case.get("expect_missing", []):
        reqs = find_requirement(result, term)
        statuses = sorted({r.status for r in reqs})
        # Không có yêu cầu nào khớp tên → coi như không tính là đáp ứng (đạt), nhưng ghi chú lại
        ok = not reqs or all(r.status == "missing" for r in reqs)
        checks.append(Check(f"'{term}' bị đánh thiếu", ok,
                            ", ".join(statuses) if reqs else "không thấy yêu cầu này trong JD đã cấu trúc"))
    return checks


def read(rel: str) -> str:
    return (SAMPLES_DIR / rel).read_text(encoding="utf-8")


# ---------- Chạy ----------

def _err(e: Exception) -> str:
    return getattr(e, "message", None) or f"{type(e).__name__}: {e}"


async def run_case(case: dict, do_suggest: bool) -> dict:
    """Một ca lỗi không làm dừng cả lượt chạy (đã tốn phí cho các ca trước)."""
    t0 = time.perf_counter()
    out: dict = {"id": case["id"], "why": case.get("why", "")}
    try:
        result = await run_analysis(read(case["cv"]), read(case["jd"]))
    except Exception as e:  # noqa: BLE001
        out.update(error=_err(e), checks=[Check("chạy phân tích", False, _err(e))])
        return out
    out["analysis"] = result
    out["checks"] = check_case(case, result)
    if do_suggest:
        try:
            sugs = await suggester.suggest(read(case["cv"]), result)
            out["suggestions"] = sugs
            out["checks"].append(Check("có gợi ý", bool(sugs) or result.overall_score >= 90, f"{len(sugs)} gợi ý"))
        except Exception as e:  # noqa: BLE001
            out["checks"].append(Check("chạy gợi ý", False, _err(e)))
    out["seconds"] = round(time.perf_counter() - t0, 1)
    return out


async def run_ranking(spec: dict) -> dict:
    t0 = time.perf_counter()
    candidates = [CandidateInput(label=p, cv_text=read(p)) for p in spec["cvs"]]
    try:
        report = await rank_candidates(read(spec["jd"]), candidates)
    except Exception as e:  # noqa: BLE001
        return {"error": _err(e), "checks": [Check("chạy xếp hạng", False, _err(e))]}
    order = [c.label for c in report.ranked]
    checks = [
        Check("không CV nào lỗi", not report.failed, "; ".join(f"{f.label}: {f.error}" for f in report.failed)),
        Check(f"hạng 1 là {spec['expect_first']}", bool(order) and order[0] == spec["expect_first"],
              order[0] if order else "-"),
        Check(f"hạng cuối là {spec['expect_last']}", bool(order) and order[-1] == spec["expect_last"],
              order[-1] if order else "-"),
    ]
    return {"report": report, "checks": checks, "seconds": round(time.perf_counter() - t0, 1)}


# ---------- Báo cáo ----------

def mark(ok: bool) -> str:
    return "✅" if ok else "❌"


def render(results: list[dict], ranking: dict | None, model: str, elapsed: float) -> str:
    all_checks = [c for r in results for c in r["checks"]] + (ranking["checks"] if ranking else [])
    passed = sum(c.ok for c in all_checks)
    lines = [
        f"# Kết quả chạy bộ mẫu — {datetime.now():%Y-%m-%d %H:%M}",
        "",
        f"- Model chính: `{model}`",
        f"- Kiểm tra đạt: **{passed}/{len(all_checks)}**",
        f"- Thời gian: {elapsed:.0f}s · Lượt gọi API: {USAGE.calls} · "
        f"Token vào/ra: {USAGE.input_tokens:,}/{USAGE.output_tokens:,}",
    ]
    for m, (n, i, o) in USAGE.by_model.items():
        lines.append(f"  - `{m}`: {n} lượt, {i:,} token vào, {o:,} token ra")
    lines += ["", "| Ca | Điểm | Kết luận | Kiểm tra |", "|---|---|---|---|"]
    for r in results:
        a: AnalysisResult | None = r.get("analysis")
        ok = sum(c.ok for c in r["checks"])
        lines.append(f"| {r['id']} | {a.overall_score if a else '-'} | {a.verdict if a else r.get('error', '')} | "
                     f"{mark(ok == len(r['checks']))} {ok}/{len(r['checks'])} |")
    for r in results:
        lines += ["", f"## {r['id']}", f"_{r['why']}_", ""]
        lines += [f"- {mark(c.ok)} {c.name}" + (f" — {c.detail}" if c.detail else "") for c in r["checks"]]
        a = r.get("analysis")
        if a:
            lines += ["", f"**Tóm tắt:** {a.summary}", "", "| Yêu cầu | Loại | Trạng thái | Bằng chứng |", "|---|---|---|---|"]
            for q in a.requirements:
                ev = " / ".join(q.evidence)[:120] if q.evidence else ""
                lines.append(f"| {q.requirement} | {q.category} | {q.status} | {ev.replace('|', '/')} |")
            parts = [f"{k} {round(v['score']) if v['score'] is not None else '–'}"
                     for k, v in a.breakdown.model_dump().items()]
            lines += ["", "**Điểm thành phần:** " + ", ".join(parts), ""]
        for s in r.get("suggestions", []) or []:
            lines.append(f"- [{s.priority}] {s.section}: {s.issue}" + (f" → _{s.after}_" if s.after else "")
                         + (f" ❓ {s.question_for_user}" if s.needs_user_input else ""))
    if ranking:
        lines += ["", "## Xếp hạng"]
        lines += [f"- {mark(c.ok)} {c.name}" + (f" — {c.detail}" if c.detail else "") for c in ranking["checks"]]
        rep = ranking.get("report")
        if rep:
            lines += [f"{c.rank}. {c.label} — {c.overall_score} ({c.required_coverage} bắt buộc)" for c in rep.ranked]
    return "\n".join(lines) + "\n"


def to_json(results: list[dict], ranking: dict | None) -> str:
    def conv(x):
        if hasattr(x, "model_dump"):
            return x.model_dump(mode="json")
        if isinstance(x, Check):
            return x.__dict__
        if isinstance(x, list):
            return [conv(i) for i in x]
        if isinstance(x, dict):
            return {k: conv(v) for k, v in x.items()}
        return x
    return json.dumps({"cases": conv(results), "ranking": conv(ranking)}, ensure_ascii=False, indent=2)


async def main(argv: list[str] | None = None, out_dir: Path | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", nargs="+", help="Chỉ chạy các ca có id này")
    ap.add_argument("--model", help="Đổi model chính (mặc định theo config)")
    ap.add_argument("--no-suggest", action="store_true", help="Bỏ bước gợi ý chỉnh sửa")
    ap.add_argument("--no-rank", action="store_true", help="Bỏ bước xếp hạng")
    args = ap.parse_args(argv)

    from app.services.llm import openai_compat

    has_key = {"gemini": gemini.api_key, "groq": openai_compat.api_key}.get(
        llm.provider(), lambda: settings.anthropic_api_key or os.environ.get("ANTHROPIC_API_KEY"))()
    if not has_key:
        print(llm.NO_KEY_MESSAGE)
        return 2
    if args.model:
        setattr(settings, {"gemini": "gemini_model_main", "groq": "compat_model_main"}.get(
            llm.provider(), "llm_model_main"), args.model)
    print(f"Nhà cung cấp: {llm.provider()} · model chính: {llm.model_name()}")

    spec = json.loads((SAMPLES_DIR / "cases.json").read_text(encoding="utf-8"))
    cases = [c for c in spec["cases"] if not args.only or c["id"] in args.only]
    track_usage()

    t0 = time.perf_counter()
    results = []
    for case in cases:  # tuần tự để dễ theo dõi và tránh rate limit
        print(f"→ {case['id']} ...", flush=True)
        r = await run_case(case, not args.no_suggest)
        ok = sum(c.ok for c in r["checks"])
        a = r.get("analysis")
        print(f"  điểm {a.overall_score if a else '-'} · đạt {ok}/{len(r['checks'])}"
              + "".join(f"\n    ❌ {c.name} — {c.detail}" for c in r["checks"] if not c.ok))
        results.append(r)
    ranking = None
    if not args.no_rank and not args.only:
        print("→ xếp hạng ...", flush=True)
        ranking = await run_ranking(spec["ranking"])
        for c in ranking["checks"]:
            print(f"  {mark(c.ok)} {c.name}" + (f" — {c.detail}" if c.detail else ""))
    elapsed = time.perf_counter() - t0

    out_dir = out_dir or SAMPLES_DIR / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    md_path = out_dir / f"run-{stamp}.md"
    md_path.write_text(render(results, ranking, f"{llm.provider()}: {llm.model_name()}", elapsed), encoding="utf-8")
    (out_dir / f"run-{stamp}.json").write_text(to_json(results, ranking), encoding="utf-8")

    all_checks = [c for r in results for c in r["checks"]] + (ranking["checks"] if ranking else [])
    failed = [c for c in all_checks if not c.ok]
    print(f"\nĐạt {len(all_checks) - len(failed)}/{len(all_checks)} kiểm tra · {USAGE.calls} lượt gọi API · "
          f"{USAGE.input_tokens:,} token vào / {USAGE.output_tokens:,} token ra")
    print(f"Báo cáo: {md_path}")
    return 1 if failed else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(asyncio.run(main()))
