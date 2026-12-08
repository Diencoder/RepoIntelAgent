import json
from typing import Dict, Any, List, Optional, Callable
from core.models import RepoData, EngineeringAuditResult, RepoHealthResult, AuditActionPlan
from core.prompts import STRATEGY_SYNTHESIS_PROMPT
from core.agentic_engine import AgenticReActEngine, ReActStep
from tools.github_fetcher import fetch_github_repository
from tools.repo_auditor import audit_engineering_quality
from tools.health_calculator import calculate_repo_health_score
from tools.dev_briefing_generator import generate_dev_briefing, extract_tech_signals


class RepoIntelAgent:
    """
    Hệ thống Agentic AI Thẩm định GitHub Repository (Autonomous ReAct Agent):
    - Điều phối vòng lặp 5 chu kỳ ReAct (Thought -> Action -> Observation -> Reflection)
    - Kết nối 6 công cụ thu thập & phân tích dữ liệu thật từ GitHub REST API
    """

    def __init__(self, gemini_api_key: Optional[str] = None, model_name: str = "gemini-3.5-flash-lite"):
        self.api_key = gemini_api_key.strip() if gemini_api_key else ""
        self.model_name = model_name
        self.engine = AgenticReActEngine(api_key=self.api_key, model_name=self.model_name)
        self.react_trajectory: List[ReActStep] = []
        self._register_tools()

    def _register_tools(self) -> None:
        self.engine.register_tool(
            name="fetch_github_repository",
            description="Lấy dữ liệu thật từ GitHub REST API (stars, forks, commits, issues, languages, root files, README)",
            parameters={"target": "GitHub URL hoặc owner/repo"},
            func=fetch_github_repository,
        )
        self.engine.register_tool(
            name="audit_engineering_quality",
            description="Kiểm toán mức độ hoàn thiện kỹ thuật (CI/CD, Tests, Packaging, Docker, License, Commit Hygiene)",
            parameters={"repo_data": "RepoData"},
            func=audit_engineering_quality,
        )
        self.engine.register_tool(
            name="calculate_repo_health_score",
            description="Tính điểm sức khỏe tổng hợp (0-100), xếp hạng A+-D và đánh giá Bus Factor",
            parameters={"repo_data": "RepoData", "audit": "EngineeringAuditResult"},
            func=calculate_repo_health_score,
        )
        self.engine.register_tool(
            name="synthesize_audit_plan",
            description="Tổng hợp kết luận thẩm định kỹ thuật và lộ trình cải tiến ưu tiên",
            parameters={"repo_data": "RepoData", "audit": "EngineeringAuditResult", "health": "RepoHealthResult"},
            func=self._synthesize_audit_plan,
        )
        self.engine.register_tool(
            name="generate_dev_briefing",
            description="Sinh tài liệu onboarding kỹ thuật và checklist tích hợp cho lập trình viên",
            parameters={"repo_data": "RepoData"},
            func=lambda r, a, h, p: generate_dev_briefing(r, a, h, p, api_key=self.api_key, model_name=self.model_name),
        )
        self.engine.register_tool(
            name="extract_tech_signals",
            description="Trích xuất bộ tín hiệu công nghệ, dependencies và cấu trúc triển khai",
            parameters={"repo_data": "RepoData"},
            func=extract_tech_signals,
        )

    def _synthesize_audit_plan(
        self,
        repo: RepoData,
        audit: EngineeringAuditResult,
        health: RepoHealthResult,
    ) -> AuditActionPlan:
        if self.api_key:
            try:
                from google import genai
                from google.genai import types

                client = genai.Client(api_key=self.api_key)
                prompt = f"""
{STRATEGY_SYNTHESIS_PROMPT}

DỮ LIỆU ĐẦU VÀO THẬT TỪ GITHUB:
- Repository: {repo.full_name} ({repo.primary_language})
- Stars: {repo.stars:,} | Forks: {repo.forks:,} | Open Issues: {repo.open_issues:,}
- License: {repo.license_name} | Archived: {repo.is_archived}
- Health Score: {health.health_score}/100 (Grade {health.grade}) | Trạng thái: {health.maintenance_status}
- Điểm mạnh: {', '.join(audit.strengths[:4])}
- Rủi ro: {', '.join(audit.risks[:4])}

Trả về JSON thuần túy theo schema:
{{
  "executive_summary": "Tóm tắt thẩm định 2-3 câu...",
  "adoption_recommendation": "{health.adoption_verdict}",
  "priority_improvements": ["P0: ...", "P1: ...", "P2: ..."],
  "security_and_governance_notes": ["Lưu ý 1", "Lưu ý 2"],
  "onboarding_steps": ["Bước 1", "Bước 2", "Bước 3"],
  "ideal_use_cases": ["Use case 1", "Use case 2"]
}}
"""
                resp = client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(temperature=0.3, response_mime_type="application/json"),
                )
                raw_txt = resp.text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                return AuditActionPlan(**json.loads(raw_txt))
            except Exception as e:
                print(f"Audit plan Gemini fallback: {e}")

        improvements: List[str] = []
        if not audit.has_tests:
            improvements.append("P0: Bổ sung bộ unit/integration test tự động (pytest/jest) để đảm bảo an toàn khi refactor.")
        if not audit.has_ci_cd:
            improvements.append("P0: Thiết lập GitHub Actions CI chạy lint và test tự động trên mọi Pull Request.")
        if not audit.has_license:
            improvements.append("P1: Khai báo file LICENSE rõ ràng (MIT/Apache-2.0) để tránh rủi ro pháp lý khi tích hợp.")
        if health.bus_factor_risk == "Cao":
            improvements.append("P1: Phân tán quyền maintainer và khuyến khích review chéo để giảm rủi ro phụ thuộc 1 cá nhân.")
        if not audit.has_docker:
            improvements.append("P2: Cân nhắc bổ sung Dockerfile / docker-compose giúp chuẩn hóa môi trường chạy thử.")
        if not improvements:
            improvements = [
                "P1: Duy trì tốc độ xử lý Open Issues hiện tại và gắn nhãn phân loại bug/enhancement rõ ràng.",
                "P2: Tiếp tục cập nhật tài liệu ví dụ sử dụng cho các phiên bản phát hành mới.",
            ]

        governance_notes = [
            f"Giấy phép hiện tại: {repo.license_name} — {'Phù hợp tích hợp thương mại/nội bộ' if audit.has_license else 'CẦN XÁC MINH PHÁP LÝ trước khi dùng trong dự án công ty'}.",
            f"Bus Factor: Mức rủi ro {health.bus_factor_risk} (Tác giả chiếm tỷ trọng cao nhất đóng góp {audit.top_author_share_pct}% trong {len(repo.recent_commits)} commit gần nhất).",
            f"Tỷ lệ tồn đọng: {health.issue_per_1k_stars} open issues trên mỗi 1.000 stars." if repo.stars > 0 else f"Số lượng open issues hiện tại: {repo.open_issues:,}.",
        ]

        onboarding_steps = [
            f"1. Clone mã nguồn: `git clone {repo.html_url}.git` (nhánh mặc định: `{repo.default_branch}`).",
            f"2. Kiểm tra tệp cấu hình môi trường phát hiện được ({', '.join([f for f in repo.root_files if f in ('pyproject.toml', 'requirements.txt', 'package.json', 'Dockerfile', 'Makefile')]) or 'README.md'}).",
            "3. Đọc kỹ các Open Issues gần đây trước khi đưa vào sử dụng để nắm rõ các lỗi đã biết (known issues).",
        ]

        use_cases = [
            f"Xây dựng/mở rộng ứng dụng hệ sinh thái {repo.primary_language} ({', '.join(repo.topics[:3]) or 'General Purpose'}).",
            "Tham khảo kiến trúc tổ chức thư mục và quy trình CI/CD cho dự án đội nhóm." if audit.has_ci_cd else "Dùng cho thử nghiệm nhanh (PoC) hoặc công cụ nội bộ sau khi kiểm tra test.",
        ]

        return AuditActionPlan(
            executive_summary=(
                f"Dự án {repo.full_name} (ngôn ngữ chính: {repo.primary_language}) đạt {health.health_score}/100 điểm sức khỏe (Hạng {health.grade}). "
                f"Trạng thái bảo trì: {health.maintenance_status} (push gần nhất cách đây {audit.days_since_last_push} ngày). "
                f"Khuyến nghị chung: {health.adoption_verdict}."
            ),
            adoption_recommendation=health.adoption_verdict,
            priority_improvements=improvements,
            security_and_governance_notes=governance_notes,
            onboarding_steps=onboarding_steps,
            ideal_use_cases=use_cases,
        )

    def run(
        self,
        target_repo: str,
        custom_goal: str = "Thẩm định chất lượng kỹ thuật, mức độ bảo trì và rủi ro tích hợp của GitHub Repository",
        github_token: Optional[str] = None,
        force_offline: bool = False,
        step_callback: Optional[Callable[[ReActStep], None]] = None,
    ) -> Dict[str, Any]:
        initial_context = {
            "target_repo": target_repo,
            "github_token": github_token.strip() if github_token else "",
            "force_offline": force_offline,
        }
        context = self.engine.run_react_loop(
            mission_goal=custom_goal,
            initial_context=initial_context,
            step_callback=step_callback,
        )
        self.react_trajectory = self.engine.trajectory

        return {
            "goal": custom_goal,
            "execution_mode": self.engine.execution_mode,
            "trajectory": self.react_trajectory,
            "repo": context.get("repo_data"),
            "audit": context.get("engineering_audit"),
            "health": context.get("health_score"),
            "action_plan": context.get("action_plan"),
            "dev_briefing": context.get("dev_briefing", {}),
            "tech_signals": context.get("tech_signals", {}),
        }
