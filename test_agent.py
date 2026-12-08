"""
Bộ kiểm thử tự động (Unit & Live Integration Test Suite) cho RepoIntelAgent.
Chạy lệnh: .venv\\Scripts\\python test_agent.py
"""
import sys
from pathlib import Path

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tools.github_fetcher import load_presets, parse_github_target, fetch_github_repository
from tools.repo_auditor import audit_engineering_quality
from tools.health_calculator import calculate_repo_health_score
from tools.report_exporter import generate_markdown_report, generate_html_report
from core.chat_assistant import answer_user_query
from core.agent import RepoIntelAgent


def run_all_tests() -> bool:
    print("=" * 64)
    print("🚀 BẮT ĐẦU KIỂM THỬ TOÀN DIỆN DỰ ÁN REPO-INTEL-AGENT")
    print("=" * 64)

    passed = 0
    total = 8

    # 1. Test URL Parser & Offline Presets
    try:
        presets = load_presets()
        assert len(presets) >= 4
        assert parse_github_target("https://github.com/tiangolo/fastapi") == ("tiangolo", "fastapi")
        assert parse_github_target("pallets/flask") == ("pallets", "flask")
        repo_off = fetch_github_repository("streamlit/streamlit", force_offline=True)
        assert repo_off.stars > 0
        print("✅ [1/8] Test URL Parser & Presets: THÀNH CÔNG")
        passed += 1
    except Exception as e:
        print(f"❌ [1/8] Test URL Parser & Presets: THẤT BẠI ({e})")

    # 2. Test Live GitHub REST API Fetch
    try:
        repo_live = fetch_github_repository("https://github.com/pallets/flask")
        assert repo_live.full_name == "pallets/flask"
        assert repo_live.stars > 10000
        assert len(repo_live.recent_commits) > 0
        print(f"✅ [2/8] Test GitHub Live API ({repo_live.stars:,} stars): THÀNH CÔNG")
        passed += 1
    except Exception as e:
        print(f"❌ [2/8] Test GitHub Live API: THẤT BẠI ({e})")
        repo_live = fetch_github_repository("pallets/flask", force_offline=True)

    # 3. Test Engineering Auditor
    try:
        audit_res = audit_engineering_quality(repo_live)
        assert len(audit_res.aspect_scores) == 5
        assert audit_res.has_readme and audit_res.has_license
        print("✅ [3/8] Test Engineering Auditor (5 khía cạnh): THÀNH CÔNG")
        passed += 1
    except Exception as e:
        print(f"❌ [3/8] Test Engineering Auditor: THẤT BẠI ({e})")

    # 4. Test Health Score Calculator
    try:
        health_res = calculate_repo_health_score(repo_live, audit_res)
        assert 0.0 <= health_res.health_score <= 100.0
        assert health_res.grade in ("A+", "A", "B", "C", "D")
        print(f"✅ [4/8] Test Health Score Calculator ({health_res.health_score}/100, {health_res.grade}): THÀNH CÔNG")
        passed += 1
    except Exception as e:
        print(f"❌ [4/8] Test Health Score Calculator: THẤT BẠI ({e})")

    # 5. Test Full ReAct Agent Pipeline + Dev Briefing & Signals
    try:
        agent = RepoIntelAgent()
        res = agent.run("pallets/flask", force_offline=True)
        assert len(res["trajectory"]) == 5
        assert "quickstart_guide" in res["dev_briefing"]
        assert "language_pct" in res["tech_signals"]
        print("✅ [5/8] Test ReAct 5-Cycle Pipeline & Dev Briefing: THÀNH CÔNG")
        passed += 1
    except Exception as e:
        print(f"❌ [5/8] Test ReAct Pipeline: THẤT BẠI ({e})")

    # 6. Test Report Exporter (MD & HTML)
    try:
        md = generate_markdown_report(res["repo"], res["audit"], res["health"], res["action_plan"])
        html = generate_html_report(res["repo"], res["audit"], res["health"], res["action_plan"])
        assert len(md) > 400 and "<html" in html and "</html>" in html
        print("✅ [6/8] Test Report Exporter (MD & HTML): THÀNH CÔNG")
        passed += 1
    except Exception as e:
        print(f"❌ [6/8] Test Report Exporter: THẤT BẠI ({e})")

    # 7. Test AI Chat Assistant
    try:
        ans1 = answer_user_query("Repo này có an toàn cho production không?", res["repo"], res["audit"], res["health"], res["action_plan"])
        ans2 = answer_user_query("dự án này là gì", res["repo"], res["audit"], res["health"], res["action_plan"])
        assert len(ans1) > 50 and "README" in ans2
        print("✅ [7/8] Test AI Chat Assistant: THÀNH CÔNG")
        passed += 1
    except Exception as e:
        print(f"❌ [7/8] Test AI Chat Assistant: THẤT BẠI ({e})")

    # 8. Test Gemini Function Calling Loop (Mocked Client)
    try:
        from unittest.mock import patch
        from types import SimpleNamespace

        call_sequence = [
            ("audit_engineering_quality", {}),  # Cố tình gọi sai thứ tự để kiểm tra tự sửa lỗi
            ("fetch_github_repository", {"target": "pallets/flask"}),
            ("audit_engineering_quality", {}),
            ("calculate_repo_health_score", {}),
            ("synthesize_audit_plan", {}),
            ("generate_dev_briefing", {}),
            ("extract_tech_signals", {}),
            (None, None),
        ]
        idx_holder = {"i": 0}

        class FakeModels:
            def generate_content(self, **kwargs):
                cfg = kwargs.get("config")
                if not getattr(cfg, "tools", None):
                    raise RuntimeError("Simulate fallback inside leaf tools")
                i = idx_holder["i"]
                idx_holder["i"] += 1
                fn_name, fn_args = call_sequence[i]
                if fn_name is None:
                    part = SimpleNamespace(text="Hoàn tất thẩm định repository.")
                    return SimpleNamespace(function_calls=[], candidates=[SimpleNamespace(content=SimpleNamespace(role="model", parts=[part]))])
                fc = SimpleNamespace(name=fn_name, args=fn_args)
                part = SimpleNamespace(text=f"Cần gọi {fn_name}.")
                return SimpleNamespace(function_calls=[fc], candidates=[SimpleNamespace(content=SimpleNamespace(role="model", parts=[part]))])

        class FakeClient:
            def __init__(self, api_key=None):
                self.models = FakeModels()

        with patch("google.genai.Client", FakeClient):
            fc_agent = RepoIntelAgent(gemini_api_key="fake-key-for-mock-test")
            fc_res = fc_agent.run("pallets/flask", force_offline=True)
            assert fc_res["execution_mode"] == "Gemini Function Calling (Autonomous ReAct)"
            assert len(fc_res["trajectory"]) == 7
            assert "Chưa có repo_data" in fc_res["trajectory"][0].observation
            assert "tự sửa thứ tự" in fc_res["trajectory"][0].reflection
            assert fc_res["health"].health_score > 0
        print("✅ [8/8] Test Gemini Function Calling Loop & Self-Correction: THÀNH CÔNG")
        passed += 1
    except Exception as e:
        print(f"❌ [8/8] Test Gemini Function Calling Loop: THẤT BẠI ({e})")

    print("=" * 64)
    print(f"🎉 KẾT QUẢ KIỂM THỬ: {passed}/{total} BÀI TEST ĐẠT ĐIỂM TỐI ĐA!")
    print("=" * 64)
    return passed == total


if __name__ == "__main__":
    sys.exit(0 if run_all_tests() else 1)
