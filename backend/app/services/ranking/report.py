"""7.2 Xuất báo cáo xếp hạng dạng Markdown (tiếng Việt)."""

from app.schemas.ranking import RankingReport

DISCLAIMER = (
    "> **Lưu ý:** Bảng xếp hạng chỉ là công cụ hỗ trợ ra quyết định, được tạo tự động từ nội dung CV "
    "(thông tin cá nhân như liên hệ, ngày sinh, giới tính, hôn nhân, quê quán đã được ẩn trước khi đánh giá). "
    "Kết quả cần được người tuyển dụng xem xét lại trước khi ra bất kỳ quyết định nào."
)


def _cell(text: str) -> str:
    return text.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").strip()


def _score(value: float) -> str:
    return f"{value:g}"


def render_ranking_markdown(report: RankingReport, concise: bool = False) -> str:
    """Báo cáo đầy đủ; `concise=True` chỉ giữ bảng xếp hạng + kỹ năng bắt buộc còn thiếu (cho agent/MCP)."""
    title = report.job_title.strip() or "(chưa rõ vị trí)"
    if concise:
        out = [f"# Xếp hạng ứng viên — {title} (rút gọn)", "",
               "> Chỉ để hỗ trợ — người tuyển dụng cần xem lại CV gốc. Thông tin cá nhân đã được ẩn trước khi chấm.", "",
               f"Tổng số CV: {report.total} · Đã xếp hạng: {len(report.ranked)} · Không xử lý được: {len(report.failed)}", ""]
        for c in report.ranked:
            missing = ", ".join(c.missing_required) if c.missing_required else "không"
            out.append(f"{c.rank}. {c.label.strip()} — {_score(c.overall_score)} điểm ({c.verdict}) · bắt buộc "
                       f"{c.required_coverage} · còn thiếu: {missing}")
        if report.failed:
            out += ["", "Không xử lý được: " + "; ".join(f"{f.label.strip()} ({f.error.strip()})" for f in report.failed)]
        out += ["", "_Bản rút gọn — gọi lại với `detail: \"full\"` để xem nhận xét và điểm mạnh từng ứng viên._"]
        return "\n".join(out).rstrip() + "\n"
    out: list[str] = [
        f"# Báo cáo xếp hạng ứng viên — {title}",
        "",
        DISCLAIMER,
        "",
        f"Tổng số CV: **{report.total}** · Đã xếp hạng: **{len(report.ranked)}** · "
        f"Không xử lý được: **{len(report.failed)}**",
        "",
        "## Bảng xếp hạng",
        "",
    ]

    if report.ranked:
        out += [
            "| Hạng | Ứng viên | Điểm | Mức độ | Kỹ năng bắt buộc |",
            "|---:|---|---:|---|:---:|",
        ]
        for c in report.ranked:
            out.append(
                f"| {c.rank} | {_cell(c.label)} | {_score(c.overall_score)} | {_cell(c.verdict)} | {c.required_coverage} |"
            )
    else:
        out.append("_Không có ứng viên nào được xếp hạng._")
    out.append("")

    if report.ranked:
        out += ["## Chi tiết từng ứng viên", ""]
        for c in report.ranked:
            out += [f"### {c.rank}. {c.label.strip()} — {_score(c.overall_score)} điểm ({c.verdict})", ""]
            if c.summary.strip():
                out += [c.summary.strip(), ""]
            out.append(f"- **Kỹ năng bắt buộc đáp ứng:** {c.required_coverage}")
            out.append(f"- **Điểm mạnh:** {', '.join(c.strengths) if c.strengths else 'chưa xác định'}")
            out.append(f"- **Còn thiếu (bắt buộc):** {', '.join(c.missing_required) if c.missing_required else 'không'}")
            out.append("")

    if report.failed:
        out += ["## CV không xử lý được", ""]
        out += [f"- **{f.label.strip()}**: {f.error.strip()}" for f in report.failed]
        out.append("")

    return "\n".join(out).rstrip() + "\n"
