import re
from typing import List, Optional
from core.models import RepoData, EngineeringAuditResult, RepoHealthResult, AuditActionPlan


def _summarize_readme(readme_text: str, max_lines: int = 6) -> List[str]:
    """Trích xuất các dòng mô tả có ý nghĩa từ README.md (bỏ badge, HTML tag và dòng trống)."""
    if not readme_text:
        return []
    lines: List[str] = []
    for raw in readme_text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith(("![", "[![", "<div", "</div", "<p", "</p", "<img", "<a ", "```", "---", "===")):
            continue
        cleaned = re.sub(r"<[^>]+>", "", line)
        cleaned = re.sub(r"^#+\s*", "", cleaned).strip()
        cleaned = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", cleaned).strip()
        if len(cleaned) >= 18:
            lines.append(cleaned)
        if len(lines) >= max_lines:
            break
    return lines


def answer_user_query(
    question: str,
    repo: RepoData,
    audit: EngineeringAuditResult,
    health: RepoHealthResult,
    action_plan: AuditActionPlan,
    api_key: Optional[str] = None,
    model_name: str = "gemini-3.5-flash-lite",
) -> str:
    """Trợ lý AI Tech Lead trả lời hỏi đáp chuyên sâu dựa trên dữ liệu và README của repository."""
    if api_key and api_key.strip():
        try:
            from google import genai

            client = genai.Client(api_key=api_key.strip())
            prompt = f"""
Bạn là Principal Software Architect đang tư vấn về GitHub Repository vừa được thẩm định:
- Repo: {repo.full_name} ({repo.primary_language})
- Mô tả: {repo.description}
- Stars: {repo.stars:,} | Forks: {repo.forks:,} | Open Issues: {repo.open_issues:,}
- Health Score: {health.health_score}/100 (Hạng {health.grade}) | Trạng thái: {health.maintenance_status}
- Khuyến nghị: {health.adoption_verdict}
- Điểm mạnh: {', '.join(audit.strengths)}
- Rủi ro: {', '.join(audit.risks)}
- Trích đoạn README: {repo.readme_excerpt[:1800]}

CÂU HỎI: "{question}"
Trả lời súc tích, rõ ràng bằng tiếng Việt, bám sát nội dung README và số liệu thực tế trên.
"""
            resp = client.models.generate_content(model=model_name, contents=prompt)
            return resp.text.strip()
        except Exception as e:
            print(f"Chat assistant Gemini error: {e}")

    q_lower = question.lower().strip()

    if any(k in q_lower for k in ["là gì", "làm gì", "mục đích", "giới thiệu", "mô tả", "chức năng", "tính năng", "tóm tắt", "what"]):
        readme_points = _summarize_readme(repo.readme_excerpt, max_lines=5)
        summary_block = "\n".join([f"- {pt}" for pt in readme_points]) if readme_points else f"- {repo.description}"
        structure_str = ", ".join([f"`{f}`" for f in repo.root_files[:10]]) or "Đang cập nhật"
        return (
            f"**Tổng quan về `{repo.full_name}`:**\n\n"
            f"{repo.description}\n\n"
            f"**Nội dung chính trích xuất từ README:**\n{summary_block}\n\n"
            f"**Thông số kỹ thuật nhanh:**\n"
            f"- Ngôn ngữ / Hệ sinh thái: `{repo.primary_language}`\n"
            f"- Thành phần thư mục gốc: {structure_str}\n"
            f"- Đánh giá sức khỏe: **{health.health_score}/100 (Hạng {health.grade})** — {health.adoption_verdict}"
        )

    if any(k in q_lower for k in ["production", "an toàn", "dùng", "tích hợp", "nên chọn"]):
        return (
            f"**Đánh giá khả năng dùng cho Production với `{repo.full_name}`:**\n\n"
            f"1. **Kết luận:** {health.adoption_verdict} (Điểm sức khỏe: **{health.health_score}/100**, Hạng **{health.grade}**).\n"
            f"2. **Mức độ bảo trì:** {health.maintenance_status} (commit gần nhất cách đây **{audit.days_since_last_push} ngày**), "
            f"rủi ro Bus Factor mức **{health.bus_factor_risk}**.\n"
            f"3. **Hạ tầng kỹ thuật:** CI/CD ({'Có' if audit.has_ci_cd else 'Chưa thấy'}), "
            f"Tests ({'Có' if audit.has_tests else 'Chưa thấy'}), Giấy phép: `{repo.license_name}`.\n"
            f"4. **Lưu ý tích hợp:** Kiểm tra danh sách open issues và cố định phiên bản (pin tag/commit) trước khi triển khai."
        )

    if any(k in q_lower for k in ["yếu", "rủi ro", "sửa", "cải thiện", "pr", "vấn đề", "thiếu"]):
        risk_lines = "\n".join([f"- {r}" for r in audit.risks]) if audit.risks else "- Không ghi nhận rủi ro nghiêm trọng ở thư mục gốc."
        imp_lines = "\n".join([f"- {i}" for i in action_plan.priority_improvements])
        return (
            f"**Các rủi ro và điểm cần ưu tiên cải thiện cho `{repo.full_name}`:**\n\n"
            f"**Rủi ro phát hiện:**\n{risk_lines}\n\n"
            f"**Lộ trình khắc phục đề xuất:**\n{imp_lines}"
        )

    if any(k in q_lower for k in ["công nghệ", "stack", "ngôn ngữ", "cài", "chạy", "setup"]):
        langs = ", ".join(list(repo.languages.keys())[:4]) or repo.primary_language
        return (
            f"**Công nghệ và hướng dẫn tiếp nhận `{repo.full_name}`:**\n\n"
            f"- **Ngôn ngữ chính:** `{repo.primary_language}` (hệ sinh thái: {langs}).\n"
            f"- **Tệp cấu hình gốc:** {', '.join([f'`{f}`' for f in repo.root_files[:10]])}.\n"
            f"- **Các bước bắt đầu:**\n" + "\n".join(action_plan.onboarding_steps)
        )

    strength_txt = audit.strengths[0].rstrip(".") if audit.strengths else "Cấu trúc dự án rõ ràng"
    next_step_txt = action_plan.priority_improvements[0].rstrip(".") if action_plan.priority_improvements else "Theo dõi lịch sử commit định kỳ"
    return (
        f"**Tóm tắt nhanh về `{repo.full_name}`:**\n\n"
        f"- **Mô tả:** {repo.description}\n"
        f"- **Điểm sức khỏe:** **{health.health_score}/100 (Hạng {health.grade})** — {health.adoption_verdict}.\n"
        f"- **Điểm mạnh nổi bật:** {strength_txt}.\n"
        f"- **Khuyến nghị tiếp theo:** {next_step_txt}.\n\n"
        f"*Gợi ý: Bạn có thể hỏi cụ thể hơn như \"Dự án này dùng công nghệ gì?\", \"Có an toàn cho Production không?\", hoặc \"Điểm yếu cần sửa là gì?\".*"
    )
