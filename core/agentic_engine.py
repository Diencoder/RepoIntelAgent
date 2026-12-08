import json
import time
from typing import Dict, Any, List, Optional, Callable
from pydantic import BaseModel, Field


class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: Dict[str, Any]


class ReActStep(BaseModel):
    iteration: int
    thought: str = Field(..., description="Suy luận nội tâm của Agent (Thought)")
    action_tool: str = Field(..., description="Tên công cụ Agent quyết định gọi (Action)")
    action_input: Dict[str, Any] = Field(default_factory=dict, description="Tham số truyền vào Tool")
    observation: str = Field("", description="Kết quả quan sát từ môi trường (Observation)")
    reflection: str = Field("", description="Tự phản tư định hình bước tiếp theo (Reflection)")
    timestamp: float = Field(default_factory=time.time)


class AgenticReActEngine:
    """
    Engine thực thi kiến trúc Agentic AI theo vòng lặp ReAct (Reasoning + Acting):
    - Khi có GEMINI_API_KEY: vận hành vòng lặp ReAct động bằng Gemini Function Calling
      (LLM tự quyết định chọn Tool, nhận FunctionResponse và tự sửa lỗi nếu thiếu bước).
    - Khi không có API key (hoặc gặp lỗi quota/mạng): tự động fallback sang chu trình 5 bước chuẩn.
    """

    def __init__(self, api_key: Optional[str] = None, model_name: str = "gemini-3.5-flash-lite"):
        self.api_key = api_key.strip() if api_key else ""
        self.model_name = model_name
        self.tools: Dict[str, Callable] = {}
        self.tool_definitions: List[ToolDefinition] = []
        self.trajectory: List[ReActStep] = []
        self.execution_mode: str = "Deterministic ReAct Fallback"

    def register_tool(self, name: str, description: str, parameters: Dict[str, Any], func: Callable) -> None:
        self.tools[name] = func
        self.tool_definitions.append(ToolDefinition(name=name, description=description, parameters=parameters))

    @staticmethod
    def _emit_step(step_callback: Optional[Callable[[ReActStep], None]], step: ReActStep) -> None:
        if step_callback:
            step_callback(step)

    def run_react_loop(
        self,
        mission_goal: str,
        initial_context: Dict[str, Any],
        step_callback: Optional[Callable[[ReActStep], None]] = None,
    ) -> Dict[str, Any]:
        self.trajectory = []
        context = dict(initial_context)

        if self.api_key:
            try:
                return self._run_gemini_function_calling_loop(mission_goal, context, step_callback)
            except Exception as exc:
                print(f"[AgenticReActEngine] Gemini Function Calling fallback: {exc}")
                self.trajectory = []

        self.execution_mode = "Deterministic ReAct Fallback"
        return self._run_deterministic_react_loop(mission_goal, context, step_callback)

    def _build_gemini_tool_declarations(self, types_mod: Any) -> List[Any]:
        """Khai báo schema các công cụ cho Gemini Function Calling."""
        empty_schema = {"type": "object", "properties": {}}
        return [
            types_mod.FunctionDeclaration(
                name="fetch_github_repository",
                description="Thu thập dữ liệu thật từ GitHub cho repository mục tiêu (metadata, commits, issues, root files, README).",
                parameters_json_schema={
                    "type": "object",
                    "properties": {
                        "target": {"type": "string", "description": "URL GitHub hoặc chuỗi owner/repo"}
                    },
                    "required": ["target"],
                },
            ),
            types_mod.FunctionDeclaration(
                name="audit_engineering_quality",
                description="Kiểm toán chất lượng kỹ thuật (CI/CD, Tests, Packaging, Docker, License, Commit Hygiene) từ dữ liệu repo đã thu thập.",
                parameters_json_schema=empty_schema,
            ),
            types_mod.FunctionDeclaration(
                name="calculate_repo_health_score",
                description="Tính điểm sức khỏe tổng hợp (0-100), xếp hạng A+-D và Bus Factor sau khi đã kiểm toán kỹ thuật.",
                parameters_json_schema=empty_schema,
            ),
            types_mod.FunctionDeclaration(
                name="synthesize_audit_plan",
                description="Tổng hợp kết luận Production Ready, điểm mạnh, rủi ro và lộ trình cải tiến P0/P1/P2.",
                parameters_json_schema=empty_schema,
            ),
            types_mod.FunctionDeclaration(
                name="generate_dev_briefing",
                description="Sinh hướng dẫn Quickstart và checklist tích hợp cho lập trình viên.",
                parameters_json_schema=empty_schema,
            ),
            types_mod.FunctionDeclaration(
                name="extract_tech_signals",
                description="Trích xuất phân bố ngôn ngữ lập trình (%) và checklist hạ tầng phát triển.",
                parameters_json_schema=empty_schema,
            ),
        ]

    def _execute_tool_call(self, fn_name: str, fn_args: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Thực thi công cụ theo yêu cầu của Gemini, trả về observation JSON và tự báo thiếu bước nếu gọi sai thứ tự."""
        target = context.get("target_repo", "")
        github_token = context.get("github_token", "")
        force_offline = bool(context.get("force_offline", False))

        if fn_name == "fetch_github_repository":
            chosen_target = fn_args.get("target") or target
            repo_data = self.tools["fetch_github_repository"](chosen_target, github_token=github_token, force_offline=force_offline)
            context["repo_data"] = repo_data
            return {
                "status": "ok",
                "full_name": repo_data.full_name,
                "data_source": repo_data.data_source,
                "stars": repo_data.stars,
                "forks": repo_data.forks,
                "open_issues": repo_data.open_issues,
                "primary_language": repo_data.primary_language,
                "license": repo_data.license_name,
                "commits_count": len(repo_data.recent_commits),
                "root_files": repo_data.root_files[:15],
            }

        if "repo_data" not in context:
            return {"status": "error", "message": "Chưa có repo_data. Hãy gọi fetch_github_repository trước."}

        repo_data = context["repo_data"]

        if fn_name == "audit_engineering_quality":
            audit_res = self.tools["audit_engineering_quality"](repo_data)
            context["engineering_audit"] = audit_res
            return {
                "status": "ok",
                "has_ci_cd": audit_res.has_ci_cd,
                "has_tests": audit_res.has_tests,
                "has_license": audit_res.has_license,
                "has_docker": audit_res.has_docker,
                "days_since_last_push": audit_res.days_since_last_push,
                "aspect_scores": audit_res.aspect_scores,
                "strengths_count": len(audit_res.strengths),
                "risks_count": len(audit_res.risks),
            }

        if fn_name == "extract_tech_signals":
            if "engineering_audit" not in context:
                return {"status": "error", "message": "Cần gọi audit_engineering_quality trước."}
            tech_signals = self.tools["extract_tech_signals"](repo_data, context["engineering_audit"])
            context["tech_signals"] = tech_signals
            return {"status": "ok", "language_pct": tech_signals.get("language_pct", {}), "checklist": tech_signals.get("checklist", {})}

        if "engineering_audit" not in context:
            return {"status": "error", "message": "Chưa có engineering_audit. Hãy gọi audit_engineering_quality trước."}

        audit_res = context["engineering_audit"]

        if fn_name == "calculate_repo_health_score":
            health_res = self.tools["calculate_repo_health_score"](repo_data, audit_res)
            context["health_score"] = health_res
            return {
                "status": "ok",
                "health_score": health_res.health_score,
                "grade": health_res.grade,
                "maintenance_status": health_res.maintenance_status,
                "bus_factor_risk": health_res.bus_factor_risk,
                "adoption_verdict": health_res.adoption_verdict,
            }

        if "health_score" not in context:
            return {"status": "error", "message": "Chưa có health_score. Hãy gọi calculate_repo_health_score trước."}

        health_res = context["health_score"]

        if fn_name == "synthesize_audit_plan":
            action_plan = self.tools["synthesize_audit_plan"](repo_data, audit_res, health_res)
            context["action_plan"] = action_plan
            return {
                "status": "ok",
                "adoption_recommendation": action_plan.adoption_recommendation,
                "priority_improvements_count": len(action_plan.priority_improvements),
            }

        if fn_name == "generate_dev_briefing":
            if "action_plan" not in context:
                return {"status": "error", "message": "Chưa có action_plan. Hãy gọi synthesize_audit_plan trước."}
            briefing = self.tools["generate_dev_briefing"](repo_data, audit_res, health_res, context["action_plan"])
            context["dev_briefing"] = briefing
            return {"status": "ok", "generated_keys": list(briefing.keys())}

        return {"status": "error", "message": f"Tool '{fn_name}' không tồn tại."}

    def _run_gemini_function_calling_loop(
        self,
        mission_goal: str,
        context: Dict[str, Any],
        step_callback: Optional[Callable[[ReActStep], None]] = None,
    ) -> Dict[str, Any]:
        """Vòng lặp ReAct thực sự do Gemini tự quyết định chọn Tool qua Function Calling."""
        from google import genai
        from google.genai import types

        self.execution_mode = "Gemini Function Calling (Autonomous ReAct)"
        client = genai.Client(api_key=self.api_key)
        tool_decls = self._build_gemini_tool_declarations(types)
        tool_obj = types.Tool(function_declarations=tool_decls)

        target = context.get("target_repo", "")
        system_prompt = (
            "Bạn là Agentic AI Thẩm định GitHub Repository vận hành theo vòng lặp ReAct.\n"
            "Hãy tự chủ lần lượt gọi các công cụ để: (1) lấy dữ liệu repo, (2) kiểm toán kỹ thuật, "
            "(3) tính điểm sức khỏe, (4) tổng hợp kế hoạch, (5) sinh hướng dẫn & trích xuất tín hiệu công nghệ.\n"
            "Trước mỗi lần gọi công cụ, hãy nêu ngắn gọn suy luận (Thought) bằng tiếng Việt."
        )
        messages: List[Any] = [
            types.Content(
                role="user",
                parts=[types.Part.from_text(text=f"Mục tiêu: {mission_goal}\nRepository mục tiêu: {target}")],
            )
        ]

        step_idx = 0
        for _ in range(8):
            resp = client.models.generate_content(
                model=self.model_name,
                contents=messages,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    tools=[tool_obj],
                    temperature=0.2,
                ),
            )

            fn_calls = getattr(resp, "function_calls", None) or []
            cand = resp.candidates[0] if getattr(resp, "candidates", None) else None
            thought_texts = []
            if cand and getattr(cand, "content", None) and getattr(cand.content, "parts", None):
                for part in cand.content.parts:
                    if getattr(part, "text", None):
                        thought_texts.append(part.text.strip())
                messages.append(cand.content)

            if not fn_calls:
                final_text = "\n".join(thought_texts).strip()
                if self.trajectory and final_text:
                    self.trajectory[-1].reflection = final_text[:320]
                break

            fn_response_parts = []
            for fc in fn_calls:
                step_idx += 1
                fn_name = fc.name
                fn_args = dict(fc.args) if fc.args else {}
                thought = " ".join(thought_texts).strip() or f"Gemini quyết định gọi công cụ `{fn_name}` để thu thập/xử lý dữ liệu cho mục tiêu."

                step = ReActStep(
                    iteration=step_idx,
                    thought=thought,
                    action_tool=f"{fn_name} (Gemini Function Calling)",
                    action_input=fn_args,
                )
                self._emit_step(step_callback, step)

                obs_dict = self._execute_tool_call(fn_name, fn_args, context)
                step.observation = json.dumps(obs_dict, ensure_ascii=False)
                step.reflection = (
                    "Công cụ trả về lỗi thiếu dữ liệu tiên quyết, Agent sẽ tự sửa thứ tự ở lượt kế tiếp."
                    if obs_dict.get("status") == "error"
                    else f"Đã hoàn thành `{fn_name}`, tiếp tục đánh giá bước kế tiếp."
                )
                self.trajectory.append(step)
                self._emit_step(step_callback, step)

                fn_response_parts.append(types.Part.from_function_response(name=fn_name, response=obs_dict))

            messages.append(types.Content(role="user", parts=fn_response_parts))

        # Bảo đảm đủ toàn bộ kết quả nếu LLM dừng sớm trước khi gọi đủ 6 tool
        self._ensure_complete_context(context, step_callback)
        return context

    def _ensure_complete_context(
        self,
        context: Dict[str, Any],
        step_callback: Optional[Callable[[ReActStep], None]] = None,
    ) -> None:
        if "repo_data" not in context:
            self._execute_tool_call("fetch_github_repository", {"target": context.get("target_repo", "")}, context)
        if "engineering_audit" not in context:
            self._execute_tool_call("audit_engineering_quality", {}, context)
        if "health_score" not in context:
            self._execute_tool_call("calculate_repo_health_score", {}, context)
        if "action_plan" not in context:
            self._execute_tool_call("synthesize_audit_plan", {}, context)
        if "dev_briefing" not in context:
            self._execute_tool_call("generate_dev_briefing", {}, context)
        if "tech_signals" not in context:
            self._execute_tool_call("extract_tech_signals", {}, context)

    def _run_deterministic_react_loop(
        self,
        mission_goal: str,
        context: Dict[str, Any],
        step_callback: Optional[Callable[[ReActStep], None]] = None,
    ) -> Dict[str, Any]:
        target = context.get("target_repo", "")
        github_token = context.get("github_token", "")
        force_offline = bool(context.get("force_offline", False))

        # Chu kỳ 1: REPO SCOUT
        step1 = ReActStep(
            iteration=1,
            thought=(
                f"Mục tiêu: '{mission_goal}'. Trước hết tôi cần kết nối GitHub REST API "
                f"để thu thập dữ liệu thật về metadata, ngôn ngữ, cấu trúc thư mục gốc, commits, open issues và README của '{target}'."
            ),
            action_tool="fetch_github_repository",
            action_input={"target": target, "live_api": not force_offline},
        )
        self._emit_step(step_callback, step1)

        repo_data = self.tools["fetch_github_repository"](target, github_token=github_token, force_offline=force_offline)
        context["repo_data"] = repo_data
        step1.observation = (
            f"[{repo_data.data_source}] Thu thập thành công '{repo_data.full_name}': "
            f"{repo_data.stars:,} Stars, {repo_data.forks:,} Forks, {repo_data.open_issues:,} Open Issues, "
            f"Ngôn ngữ chính: {repo_data.primary_language}, {len(repo_data.recent_commits)} commits gần nhất."
        )
        step1.reflection = (
            "Dữ liệu thô từ GitHub đã sẵn sàng. Bước tiếp theo cần kiểm toán cấu trúc kỹ thuật "
            "(CI/CD, Tests, Packaging, License, README) và phân tích chất lượng commit."
        )
        self.trajectory.append(step1)
        self._emit_step(step_callback, step1)

        # Chu kỳ 2: ENGINEERING & CI/CD AUDITOR
        step2 = ReActStep(
            iteration=2,
            thought=(
                f"Không thể chỉ nhìn số Stars ({repo_data.stars:,}) để đánh giá chất lượng. "
                "Tôi cần kiểm tra xem dự án có thư mục tests, CI/CD (.github), packaging, giấy phép rõ ràng và mức độ cập nhật gần đây hay không."
            ),
            action_tool="audit_engineering_quality",
            action_input={"repo": repo_data.full_name, "root_files_count": len(repo_data.root_files)},
        )
        self._emit_step(step_callback, step2)

        audit_res = self.tools["audit_engineering_quality"](repo_data)
        context["engineering_audit"] = audit_res
        step2.observation = (
            f"CI/CD={'Có' if audit_res.has_ci_cd else 'Không'}, Tests={'Có' if audit_res.has_tests else 'Không'}, "
            f"License={'Có' if audit_res.has_license else 'Không'}, Đẩy code cách đây {audit_res.days_since_last_push} ngày. "
            f"Phát hiện {len(audit_res.strengths)} điểm mạnh và {len(audit_res.risks)} rủi ro kỹ thuật."
        )
        step2.reflection = (
            "Đã có các chỉ số kỹ thuật định tính. Bây giờ cần gọi công cụ toán học độc lập "
            "để chấm điểm sức khỏe tổng hợp (0–100) và đánh giá Bus Factor."
        )
        self.trajectory.append(step2)
        self._emit_step(step_callback, step2)

        # Chu kỳ 3: HEALTH & RISK CALCULATOR
        step3 = ReActStep(
            iteration=3,
            thought=(
                "Cần tách riêng phép tính điểm số sang công cụ toán học xác định để tránh LLM tự ước lượng cảm tính. "
                "Gọi công cụ tính Health Score (0-100), xếp hạng (A+ đến D) và đánh giá rủi ro bảo trì."
            ),
            action_tool="calculate_repo_health_score",
            action_input={"repo": repo_data.full_name, "stars": repo_data.stars, "days_since_push": audit_res.days_since_last_push},
        )
        self._emit_step(step_callback, step3)

        health_res = self.tools["calculate_repo_health_score"](repo_data, audit_res)
        context["health_score"] = health_res
        step3.observation = (
            f"Health Score: {health_res.health_score}/100 (Hạng {health_res.grade}). "
            f"Bảo trì: {health_res.maintenance_status} | Bus Factor Risk: {health_res.bus_factor_risk} | "
            f"Kết luận: {health_res.adoption_verdict}."
        )
        if health_res.health_score < 65 or repo_data.is_archived:
            step3.reflection = (
                "CẢNH BÁO RỦI RO: Điểm sức khỏe ở mức trung bình/thấp hoặc dự án đã lưu trữ. "
                "Bước tổng hợp chiến lược cần nhấn mạnh phương án dự phòng và kế hoạch khắc phục ưu tiên."
            )
        else:
            step3.reflection = (
                "Dự án đạt ngưỡng sức khỏe tốt. Chuyển sang tổng hợp bản báo cáo thẩm định kỹ thuật "
                "và lộ trình cải tiến cho đội ngũ phát triển."
            )
        self.trajectory.append(step3)
        self._emit_step(step_callback, step3)

        # Chu kỳ 4: TECHNICAL DUE-DILIGENCE STRATEGIST
        step4 = ReActStep(
            iteration=4,
            thought=(
                "Tổng hợp chéo dữ liệu định lượng (Health Score, tỷ lệ Issue, ngôn ngữ) và định tính (README, commits, issues) "
                "để xuất bản kế hoạch hành động thẩm định kỹ thuật."
            ),
            action_tool="synthesize_audit_plan",
            action_input={"grade": health_res.grade, "verdict": health_res.adoption_verdict},
        )
        self._emit_step(step_callback, step4)

        action_plan = self.tools["synthesize_audit_plan"](repo_data, audit_res, health_res)
        context["action_plan"] = action_plan
        step4.observation = (
            f"Hoàn thành kết luận thẩm định: '{action_plan.adoption_recommendation}'. "
            f"Đã lập {len(action_plan.priority_improvements)} đề xuất cải tiến ưu tiên."
        )
        step4.reflection = "Cần trích xuất thêm tóm tắt công nghệ & checklist onboarding cho lập trình viên tiếp nhận."
        self.trajectory.append(step4)
        self._emit_step(step_callback, step4)

        # Chu kỳ 5: DEVELOPER BRIEFING & TECH SIGNALS
        step5 = ReActStep(
            iteration=5,
            thought="Kích hoạt công cụ sinh tài liệu onboarding kỹ thuật và tóm tắt cấu hình công nghệ của repository.",
            action_tool="generate_dev_briefing + extract_tech_signals",
            action_input={"primary_language": repo_data.primary_language},
        )
        self._emit_step(step_callback, step5)

        briefing = self.tools["generate_dev_briefing"](repo_data, audit_res, health_res, action_plan)
        tech_signals = self.tools["extract_tech_signals"](repo_data, audit_res)
        context["dev_briefing"] = briefing
        context["tech_signals"] = tech_signals

        step5.observation = "Đã hoàn tất bảng tóm tắt Tech Stack, hướng dẫn Quickstart và checklist kiểm tra trước khi tích hợp."
        step5.reflection = "TOÀN BỘ QUY TRÌNH THẨM ĐỊNH GITHUB REPOSITORY ĐÃ HOÀN TẤT (FINISH MISSION)."
        self.trajectory.append(step5)
        self._emit_step(step_callback, step5)

        return context
