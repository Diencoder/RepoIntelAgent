import json
from typing import Dict, List, Optional
from core.models import RepoData, EngineeringAuditResult, RepoHealthResult, AuditActionPlan


def extract_tech_signals(repo: RepoData, audit: EngineeringAuditResult) -> Dict[str, object]:
    """Trích xuất phân bố ngôn ngữ (%) và các tín hiệu hạ tầng phát triển."""
    total_bytes = sum(repo.languages.values()) or 1
    lang_breakdown = {}
    for lang, b in sorted(repo.languages.items(), key=lambda x: x[1], reverse=True)[:6]:
        pct = round((b / total_bytes) * 100, 1)
        if pct >= 0.5:
            lang_breakdown[lang] = pct
    if not lang_breakdown and repo.languages:
        top_lang, top_bytes = max(repo.languages.items(), key=lambda x: x[1])
        lang_breakdown[top_lang] = round((top_bytes / total_bytes) * 100, 1)

    config_files = [
        f for f in repo.root_files
        if f.lower() in (
            "pyproject.toml", "requirements.txt", "setup.py", "package.json",
            "cargo.toml", "go.mod", "dockerfile", "docker-compose.yml", "makefile", ".github"
        )
    ]

    return {
        "language_pct": lang_breakdown,
        "config_files": config_files,
        "topics": repo.topics[:8],
        "checklist": {
            "README": audit.has_readme,
            "LICENSE": audit.has_license,
            "Tests": audit.has_tests,
            "CI/CD": audit.has_ci_cd,
            "Packaging": audit.has_packaging,
            "Docker": audit.has_docker,
        },
    }


def generate_dev_briefing(
    repo: RepoData,
    audit: EngineeringAuditResult,
    health: RepoHealthResult,
    action_plan: AuditActionPlan,
    api_key: Optional[str] = None,
    model_name: str = "gemini-3.5-flash-lite",
) -> Dict[str, str]:
    """Sinh bản tóm tắt kỹ thuật, Quickstart & Checklist tiếp nhận mã nguồn cho lập trình viên."""
    if api_key and api_key.strip():
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=api_key.strip())
            prompt = f"""
Bạn là Staff Engineer viết hướng dẫn tiếp nhận nhanh (Developer Briefing) cho repository `{repo.full_name}`:
- Ngôn ngữ: {repo.primary_language} | Health Score: {health.health_score}/100 ({health.grade})
- Root files: {', '.join(repo.root_files[:15])}
- README excerpt: {repo.readme_excerpt[:1200]}

Trả về JSON thuần túy với 2 trường:
{{
  "quickstart_guide": "Hướng dẫn clone, cài đặt và chạy thử ngắn gọn bằng tiếng Việt",
  "integration_checklist": "5 gạch đầu dòng cần kiểm tra trước khi đưa vào dự án"
}}
"""
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.3, response_mime_type="application/json"),
            )
            raw_txt = resp.text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
            return json.loads(raw_txt)
        except Exception as e:
            print(f"Dev briefing Gemini fallback: {e}")

    cfg_list = ", ".join(repo.root_files[:10]) or "README.md"
    quickstart = (
        f"### 🚀 Hướng dẫn tiếp nhận nhanh `{repo.full_name}`\n\n"
        f"1. **Clone mã nguồn:**\n"
        f"   ```bash\n   git clone {repo.html_url}.git\n   cd {repo.name}\n   ```\n"
        f"2. **Nhánh mặc định & Dung lượng:** Nhánh `{repo.default_branch}` (~{repo.size_kb:,} KB).\n"
        f"3. **Tệp gốc phát hiện:** `{cfg_list}`.\n"
        f"4. **Tài liệu chính thức:** {repo.homepage or repo.html_url}"
    )

    checklist_items: List[str] = [
        f"- [{'x' if audit.has_license else ' '}] Xác nhận giấy phép sử dụng (`{repo.license_name}`).",
        f"- [{'x' if audit.has_tests else ' '}] Kiểm tra và chạy thử bộ kiểm thử tự động.",
        f"- [{'x' if audit.has_ci_cd else ' '}] Xem cấu hình CI/CD để nắm quy chuẩn lint/build.",
        f"- [ ] Kiểm tra các Open Issues gần nhất ({repo.open_issues:,} issues đang mở).",
        f"- [ ] Ghim phiên bản phát hành ổn định (Release/Tag) trước khi đưa vào Production.",
    ]

    return {
        "quickstart_guide": quickstart,
        "integration_checklist": "\n".join(checklist_items),
    }

