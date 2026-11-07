"""Đánh giá MCP server cvmatch_mcp bằng Claude thật (Phase 4 của mcp-builder), viết lại cho SDK `mcp` 2.x.

Script gốc của mcp-builder (scripts/evaluation.py + connections.py) dùng API `mcp` 1.x
(`ClientSession`, `tool.inputSchema`) và chỉ xử lý một tool_use mỗi lượt. Bản này:
- kết nối cvmatch_mcp qua stdio bằng `mcp.client.Client` (v2), đọc `tool.input_schema`;
- chạy vòng lặp agent với Claude, xử lý mọi tool_use trong một lượt;
- tạo bản .docx từ docs/samples/cv/*.txt (tool chỉ nhận PDF/DOCX/ảnh) và thay placeholder trong câu hỏi.

Agent có thể là Claude hoặc Gemini (theo LLM_PROVIDER, hoặc chọn bằng --agent); các tool bên trong server
cũng dùng nhà cung cấp theo backend/.env.

Cách chạy (trong thư mục backend, cần GEMINI_API_KEY hoặc ANTHROPIC_API_KEY trong backend/.env):
    .venv\\Scripts\\python scripts\\mcp_eval.py                       # 10 câu trong docs/samples/mcp_evaluation.xml
    .venv\\Scripts\\python scripts\\mcp_eval.py --only 1 3 --agent gemini
Báo cáo: docs/samples/results/mcp-eval-<thời gian>.md. Mã thoát: 0 = đúng hết, 1 = có câu sai, 2 = thiếu API key.
Lưu ý: mỗi câu gồm vài lượt gọi AI cho agent CỘNG lượt gọi AI bên trong tool — gói miễn phí của Gemini giới hạn
số lượt/phút, nên có thể gặp lỗi 429; khi đó chạy lại từng câu bằng --only.
"""

import argparse
import asyncio
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

import docx
from mcp import StdioServerParameters
from mcp.client import Client

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings  # noqa: E402
from app.services.llm import client as llm  # noqa: E402
from app.services.llm import gemini  # noqa: E402

SAMPLES_DIR = BACKEND_DIR.parent / "docs" / "samples"
RESULTS_DIR = SAMPLES_DIR / "results"
MAX_TURNS = 12

EVALUATION_PROMPT = """You are an AI assistant with access to tools.

When given a task, you MUST:
1. Use the available tools to complete the task
2. Provide summary of each step in your approach, wrapped in <summary> tags
3. Provide feedback on the tools provided, wrapped in <feedback> tags
4. Provide your final response, wrapped in <response> tags

Feedback: comment on tool names, parameter documentation, descriptions, errors encountered and output size;
be specific and actionable.

Response Requirements:
- Your response should be concise and directly address what was asked
- Always wrap your final response in <response> tags
- If you cannot solve the task return <response>NOT_FOUND</response>
- For numeric responses, provide just the number
- For names or text, provide the exact text requested
- Your response should go last"""


# ---------- Chuẩn bị dữ liệu ----------

def build_cv_docx(out_dir: Path) -> Path:
    """docs/samples/cv/*.txt → out_dir/*.docx (mỗi dòng một đoạn)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.docx"):
        old.unlink()
    for txt in sorted((SAMPLES_DIR / "cv").glob("*.txt")):
        d = docx.Document()
        for line in txt.read_text(encoding="utf-8").splitlines():
            d.add_paragraph(line)
        d.save(out_dir / f"{txt.stem}.docx")
    return out_dir


def load_questions(path: Path, cv_dir: Path) -> list[dict]:
    root = ET.parse(path).getroot()
    jd = lambda m: (SAMPLES_DIR / "jd" / f"{m.group(1)}.txt").read_text(encoding="utf-8").strip()  # noqa: E731
    out = []
    for i, qa in enumerate(root.findall(".//qa_pair"), start=1):
        q = (qa.findtext("question") or "").strip().replace("{CV_DIR}", str(cv_dir))
        q = re.sub(r"\{JD:([\w-]+)\}", jd, q)
        out.append({"index": i, "question": q, "answer": (qa.findtext("answer") or "").strip()})
    return out


def extract_tag(text: str, tag: str) -> str | None:
    found = re.findall(rf"<{tag}>(.*?)</{tag}>", text or "", re.DOTALL)
    return found[-1].strip() if found else None


def normalize_answer(s: str | None) -> str:
    return (s or "").strip().strip(".").strip("`'\"").strip().casefold()


# ---------- Vòng lặp agent ----------

def tool_specs(tools) -> list[dict]:
    return [{"name": t.name, "description": t.description or "", "input_schema": t.input_schema} for t in tools]


def result_text(result) -> str:
    parts = [getattr(c, "text", "") for c in (result.content or [])]
    text = "\n".join(p for p in parts if p)
    return ("[TOOL ERROR] " if result.is_error else "") + text


async def run_tool(mcp_client, name: str, args: dict, metrics: dict) -> tuple[str, bool]:
    t0 = time.perf_counter()
    try:
        r = await mcp_client.call_tool(name, args)
        content, is_error = result_text(r), bool(r.is_error)
    except Exception as e:  # noqa: BLE001 — lỗi giao thức cũng là phản hồi cho agent
        content, is_error = f"Error executing tool {name}: {type(e).__name__}: {e}", True
    m = metrics.setdefault(name, {"count": 0, "seconds": [], "errors": 0})
    m["count"] += 1
    m["seconds"].append(round(time.perf_counter() - t0, 1))
    m["errors"] += int(is_error)
    return content, is_error


async def agent_loop_gemini(gemini_client, model: str, question: str, tools: list[dict], mcp_client) -> tuple[str, dict]:
    """Vòng lặp agent bằng Gemini (function calling thủ công, tắt automatic function calling)."""
    from google.genai import types

    config = types.GenerateContentConfig(
        system_instruction=EVALUATION_PROMPT, max_output_tokens=8000,
        tools=[types.Tool(function_declarations=[
            types.FunctionDeclaration(name=t["name"], description=t["description"], parameters_json_schema=t["input_schema"])
            for t in tools
        ])],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    contents = [types.Content(role="user", parts=[types.Part(text=question)])]
    metrics: dict[str, dict] = {}
    final_text = ""
    for _ in range(MAX_TURNS):
        resp = await gemini_client.aio.models.generate_content(model=model, contents=contents, config=config)
        if resp.candidates and resp.candidates[0].content:
            contents.append(resp.candidates[0].content)
        calls = resp.function_calls or []
        if not calls:
            final_text = resp.text or ""
            break
        parts = []
        for fc in calls:
            content, is_error = await run_tool(mcp_client, fc.name, dict(fc.args or {}), metrics)
            parts.append(types.Part.from_function_response(
                name=fc.name, response={"error": content} if is_error else {"result": content}))
        contents.append(types.Content(role="user", parts=parts))
    return final_text, metrics


RATE_LIMIT_RETRIES = 8


async def _create_with_rate_limit(client, **kwargs):
    """Gói miễn phí Groq giới hạn token/phút: chờ theo thời gian máy chủ yêu cầu ("try again in Xs") rồi gọi lại."""
    import openai

    for attempt in range(RATE_LIMIT_RETRIES + 1):
        try:
            return await client.chat.completions.create(**kwargs)
        except openai.RateLimitError as e:
            if attempt == RATE_LIMIT_RETRIES or "per day" in str(e).lower():
                raise
            m = re.search(r"try again in ([\d.]+)s", str(e))
            header = getattr(getattr(e, "response", None), "headers", {}) or {}
            wait = float(m.group(1)) if m else float(header.get("retry-after", 0) or 15)
            await asyncio.sleep(min(60.0, wait + 1.0))


async def agent_loop_openai(client, model: str, question: str, tools: list[dict], mcp_client) -> tuple[str, dict]:
    """Vòng lặp agent qua API chuẩn OpenAI (Groq…): chat.completions + tool_calls."""
    specs = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                               "parameters": t["input_schema"]}} for t in tools]
    messages: list[dict] = [{"role": "system", "content": EVALUATION_PROMPT}, {"role": "user", "content": question}]
    metrics: dict[str, dict] = {}
    final_text = ""
    extra = {"reasoning_effort": "medium"} if "gpt-oss" in model else {}
    for _ in range(MAX_TURNS):
        resp = await _create_with_rate_limit(client, model=model, messages=messages, tools=specs, max_tokens=4000,
                                             **extra)
        msg = resp.choices[0].message
        calls = msg.tool_calls or []
        messages.append({"role": "assistant", "content": msg.content or "",
                         **({"tool_calls": [c.model_dump() for c in calls]} if calls else {})})
        if not calls:
            final_text = msg.content or ""
            break
        for c in calls:
            try:
                args = json.loads(c.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            content, _ = await run_tool(mcp_client, c.function.name, args, metrics)
            messages.append({"role": "tool", "tool_call_id": c.id, "content": content})
    return final_text, metrics


async def agent_loop(anthropic_client, model: str, question: str, tools: list[dict], mcp_client) -> tuple[str, dict]:
    messages = [{"role": "user", "content": question}]
    metrics: dict[str, dict] = {}
    final_text = ""
    for _ in range(MAX_TURNS):
        resp = await anthropic_client.messages.create(
            model=model, max_tokens=8000, system=EVALUATION_PROMPT, messages=messages, tools=tools,
            thinking={"type": "adaptive"},
        )
        messages.append({"role": "assistant", "content": resp.content})
        final_text = "\n".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
        if resp.stop_reason != "tool_use":
            break
        results = []
        for block in (b for b in resp.content if getattr(b, "type", "") == "tool_use"):
            content, is_error = await run_tool(mcp_client, block.name, block.input, metrics)
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": content, "is_error": is_error})
        messages.append({"role": "user", "content": results})
    return final_text, metrics


# ---------- Báo cáo ----------

def render(results: list[dict], model: str) -> str:
    correct = sum(r["correct"] for r in results)
    n = len(results) or 1
    lines = [
        f"# Đánh giá MCP cvmatch_mcp — {datetime.now():%Y-%m-%d %H:%M}", "",
        f"- Model agent: `{model}`",
        f"- Đúng: **{correct}/{len(results)}** ({correct / n * 100:.0f}%)",
        f"- Thời gian trung bình: {sum(r['seconds'] for r in results) / n:.1f}s/câu · "
        f"Số lượt gọi tool trung bình: {sum(r['tool_calls'] for r in results) / n:.1f}", "",
    ]
    for r in results:
        lines += [
            f"## Câu {r['index']} {'✅' if r['correct'] else '❌'}", "",
            f"**Câu hỏi:** {r['question'][:300]}{'…' if len(r['question']) > 300 else ''}", "",
            f"**Đáp án:** `{r['expected']}` · **Agent trả lời:** `{r['actual']}` · {r['seconds']:.0f}s", "",
            f"**Tool đã gọi:** `{json.dumps(r['metrics'], ensure_ascii=False)}`", "",
            f"**Tóm tắt của agent:**\n\n{r['summary'] or 'N/A'}", "",
            f"**Góp ý về tool:**\n\n{r['feedback'] or 'N/A'}", "", "---", "",
        ]
    return "\n".join(lines)


# ---------- Điểm vào ----------

async def main(argv: list[str] | None = None, agent_client=None, agent: str | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--eval-file", type=Path, default=SAMPLES_DIR / "mcp_evaluation.xml")
    ap.add_argument("--only", nargs="+", type=int, help="Chỉ chạy các câu có số thứ tự này (bắt đầu từ 1)")
    ap.add_argument("--agent", choices=["claude", "gemini", "groq"],
                    help="AI đóng vai agent (mặc định: theo LLM_PROVIDER)")
    ap.add_argument("--model", help="Model cho agent (mặc định: model chính của nhà cung cấp đang dùng)")
    ap.add_argument("--out-dir", type=Path, default=RESULTS_DIR)
    args = ap.parse_args(argv)

    from app.services.llm import openai_compat

    agent = agent or args.agent or llm.provider()
    if agent_client is None:
        try:
            agent_client = {"gemini": gemini.get_client, "groq": openai_compat.get_client}.get(agent, llm.get_client)()
        except llm.LLMError as e:
            print(e.message)
            return 2
        if agent == "claude" and not (settings.anthropic_api_key or os.environ.get("ANTHROPIC_API_KEY")):
            print(llm.NO_KEY_MESSAGE)
            return 2
    model = args.model or {"gemini": settings.gemini_model_main, "groq": settings.compat_model_main}.get(
        agent, settings.llm_model_main)
    loop = {"gemini": agent_loop_gemini, "groq": agent_loop_openai}.get(agent, agent_loop)

    cv_dir = build_cv_docx(args.out_dir / "cv_docx")
    questions = [q for q in load_questions(args.eval_file, cv_dir) if not args.only or q["index"] in args.only]

    server = StdioServerParameters(
        command=sys.executable, args=["-m", "cvmatch_mcp"], cwd=str(BACKEND_DIR),
        env={**os.environ, "PYTHONPATH": str(BACKEND_DIR), "PYTHONIOENCODING": "utf-8"},
    )
    results = []
    async with Client(server) as mcp_client:
        listed = await mcp_client.list_tools()
        tools = tool_specs(getattr(listed, "tools", listed))
        print(f"Đã kết nối cvmatch_mcp: {len(tools)} tool · {len(questions)} câu hỏi · model {model}")
        for q in questions:
            print(f"→ Câu {q['index']} ...", flush=True)
            t0 = time.perf_counter()
            try:
                text, metrics = await loop(agent_client, model, q["question"], tools, mcp_client)
            except Exception as e:  # noqa: BLE001 — một câu lỗi không dừng cả lượt (đã tốn phí)
                text, metrics = f"<response>ERROR: {type(e).__name__}: {getattr(e, 'message', e)}</response>", {}
            actual = extract_tag(text, "response")
            ok = normalize_answer(actual) == normalize_answer(q["answer"])
            results.append({
                "index": q["index"], "question": q["question"], "expected": q["answer"], "actual": actual,
                "correct": ok, "seconds": time.perf_counter() - t0, "metrics": metrics,
                "tool_calls": sum(m["count"] for m in metrics.values()),
                "summary": extract_tag(text, "summary"), "feedback": extract_tag(text, "feedback"),
            })
            print(f"  {'✅' if ok else '❌'} đáp án {q['answer']!r} · agent {actual!r}")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    path = args.out_dir / f"mcp-eval-{datetime.now():%Y%m%d-%H%M%S}.md"
    path.write_text(render(results, model), encoding="utf-8")
    correct = sum(r["correct"] for r in results)
    print(f"\nĐúng {correct}/{len(results)} · Báo cáo: {path}")
    return 0 if correct == len(results) else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(asyncio.run(main()))
