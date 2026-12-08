import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

from config import GEMINI_API_KEY, GITHUB_TOKEN
from core.agent import RepoIntelAgent
from core.chat_assistant import answer_user_query
from tools.report_exporter import generate_markdown_report, generate_html_report

st.set_page_config(
    page_title="RepoIntel — Phân tích GitHub Repository",
    page_icon="R",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

    html, body, [class*="css"], .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        background-color: #f8fafc !important;
        color: #0f172a !important;
    }

    .block-container {
        max-width: 1180px !important;
        padding-top: 2rem !important;
        padding-bottom: 3rem !important;
    }

    .stDeployButton, [data-testid="stToolbar"], #MainMenu, footer, header[data-testid="stHeader"] {
        display: none !important;
        visibility: hidden !important;
    }

    .top-bar {
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        border-bottom: 1px solid #e2e8f0;
        padding-bottom: 14px;
        margin-bottom: 18px;
    }
    .app-title {
        font-size: 22px;
        font-weight: 700;
        color: #0f172a;
        letter-spacing: -0.02em;
        margin: 0 0 4px 0;
    }
    .app-subtitle {
        font-size: 13.5px;
        color: #64748b;
        margin: 0;
    }

    .metric-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 16px 18px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .metric-label {
        font-size: 11px;
        font-weight: 600;
        color: #64748b;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 6px;
    }
    .metric-value {
        font-size: 22px;
        font-weight: 700;
        color: #0f172a;
        font-family: 'JetBrains Mono', monospace;
        margin: 2px 0 4px 0;
    }
    .metric-sub {
        font-size: 12px;
        color: #64748b;
    }

    .panel-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 18px 20px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        margin-bottom: 14px;
    }
    .panel-title {
        font-size: 13px;
        font-weight: 600;
        color: #0f172a;
        margin-bottom: 10px;
        padding-bottom: 8px;
        border-bottom: 1px solid #f1f5f9;
    }

    .repo-header-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 14px;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
    }
    .repo-name-link {
        font-size: 18px;
        font-weight: 700;
        color: #1d4ed8 !important;
        text-decoration: none;
    }
    .repo-name-link:hover {
        text-decoration: underline;
    }
    .repo-meta-line {
        font-size: 12.5px;
        color: #64748b;
        margin-top: 4px;
    }

    .check-pill-ok {
        background: #f0fdf4;
        border: 1px solid #bbf7d0;
        color: #166534;
        padding: 9px 10px;
        border-radius: 8px;
        font-size: 12.5px;
        font-weight: 600;
        text-align: center;
    }
    .check-pill-miss {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        color: #64748b;
        padding: 9px 10px;
        border-radius: 8px;
        font-size: 12.5px;
        font-weight: 500;
        text-align: center;
    }

    .step-row {
        border: 1px solid #e2e8f0;
        border-left: 3px solid #2563eb;
        border-radius: 6px;
        padding: 12px 14px;
        margin-bottom: 10px;
        background: #ffffff;
        font-size: 13px;
    }
    .step-meta {
        font-family: 'JetBrains Mono', monospace;
        font-size: 11.5px;
        color: #2563eb;
        font-weight: 600;
        margin-bottom: 6px;
    }

    .chat-user-box {
        background: #eff6ff;
        border: 1px solid #bfdbfe;
        border-radius: 8px;
        padding: 10px 14px;
        margin: 8px 0 6px 0;
        font-size: 13.5px;
        color: #1e3a8a;
        font-weight: 500;
    }
    .chat-ai-label {
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #2563eb;
        margin-bottom: 4px;
    }

    div.stButton > button[kind="primary"],
    div[data-testid="stFormSubmitButton"] > button {
        background-color: #2563eb !important;
        color: #ffffff !important;
        border: 1px solid #2563eb !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
    }
    div.stButton > button[kind="primary"]:hover,
    div[data-testid="stFormSubmitButton"] > button:hover {
        background-color: #1d4ed8 !important;
        border-color: #1d4ed8 !important;
    }

    .stTabs [data-baseweb="tab-list"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 8px;
        padding: 4px 8px;
        gap: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 13px;
        font-weight: 600;
        color: #64748b;
        padding: 8px 14px;
    }
    .stTabs [aria-selected="true"] {
        color: #2563eb !important;
        border-bottom: 2px solid #2563eb !important;
    }
</style>
""", unsafe_allow_html=True)

if "agent_result" not in st.session_state:
    st.session_state.agent_result = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# ==============================================================
# HEADER GỌN GÀNG + POPOVER CẤU HÌNH API (KHÔNG CẦN SIDEBAR TRỐNG)
# ==============================================================
h_left, h_right = st.columns([6, 1.3])
with h_left:
    st.markdown("""
    <div style="margin-bottom: 8px;">
        <div class="app-title">RepoIntel — Phân tích & Thẩm định GitHub Repository</div>
        <p class="app-subtitle">Truy xuất dữ liệu trực tiếp từ GitHub, kiểm toán cấu trúc kỹ thuật và đánh giá mức độ sẵn sàng Production.</p>
    </div>
    """, unsafe_allow_html=True)
with h_right:
    with st.popover("Cài đặt API", use_container_width=True):
        github_token_input = st.text_input(
            "GitHub Token (tùy chọn)",
            value=GITHUB_TOKEN,
            type="password",
            help="Nâng giới hạn GitHub REST API từ 60 lên 5.000 lượt/giờ.",
        )
        api_key_input = st.text_input(
            "Gemini API Key (tùy chọn)",
            value=GEMINI_API_KEY,
            type="password",
            key="gemini_api_key_input",
        )
        model_choice = st.selectbox("Mô hình AI", ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.6-flash"], index=0)

mission_dict = {
    "Thẩm định toàn diện (Production & Bảo trì)": "Thẩm định toàn diện chất lượng kỹ thuật, mức độ bảo trì và rủi ro đưa vào Production",
    "Đánh giá cộng đồng & Bus Factor": "Phân tích mức độ hoạt động, cộng đồng đóng góp và rủi ro phụ thuộc cá nhân (Bus Factor)",
    "Kiểm toán kỹ thuật & Đề xuất cải tiến": "Kiểm toán CI/CD, kiểm thử, tài liệu và đề xuất danh sách cải tiến ưu tiên",
}

with st.form("repo_url_form", clear_on_submit=False):
    col_url, col_goal, col_btn = st.columns([4.4, 2.2, 1.1])
    with col_url:
        target_repo = st.text_input(
            "Liên kết GitHub hoặc owner/repo",
            value="https://github.com/tiangolo/fastapi",
            placeholder="https://github.com/owner/repo hoặc owner/repo",
            label_visibility="collapsed",
        )
    with col_goal:
        chosen_mission_key = st.selectbox(
            "Mục tiêu phân tích",
            list(mission_dict.keys()),
            label_visibility="collapsed",
        )
    with col_btn:
        trigger_run = st.form_submit_button("Phân tích", type="primary", use_container_width=True)

chosen_mission = mission_dict[chosen_mission_key]

if trigger_run:
    if not target_repo.strip():
        st.error("Vui lòng nhập đường dẫn GitHub hoặc `owner/repo`.")
    else:
        try:
            with st.status("Đang thu thập dữ liệu từ GitHub và kiểm toán...", expanded=True) as status_box:
                agent = RepoIntelAgent(gemini_api_key=api_key_input, model_name=model_choice)

                def on_step_update(step):
                    status_box.write(f"Bước {step.iteration}/5 — `{step.action_tool}`")

                result = agent.run(
                    target_repo=target_repo.strip(),
                    custom_goal=chosen_mission,
                    github_token=github_token_input,
                    force_offline=False,
                    step_callback=on_step_update,
                )
                status_box.update(label="Hoàn tất phân tích repository.", state="complete", expanded=False)
                st.session_state.agent_result = result
                st.session_state.chat_history = []
                st.rerun()
        except Exception as exc:
            st.error(f"Không thể phân tích repository: {exc}")

# ==============================================================
# MÀN HÌNH CHỜ TỐI GIẢN
# ==============================================================
if st.session_state.agent_result is None:
    st.markdown(
        """
        <div class="panel-card" style="margin-top:8px;">
            <div class="panel-title">Quy trình phân tích 4 bước</div>
            <div style="font-size:13.5px; color:#475569; line-height:1.75;">
                1. <strong>Thu thập dữ liệu thật:</strong> Đọc metadata, phân bố ngôn ngữ, thư mục gốc, 15 commits gần nhất, open issues và nội dung README từ GitHub.<br>
                2. <strong>Kiểm toán kỹ thuật:</strong> Kiểm tra CI/CD, bộ kiểm thử tự động, tệp đóng gói, Docker, giấy phép và tần suất cập nhật.<br>
                3. <strong>Chấm điểm định lượng:</strong> Tính Health Score (0–100), xếp hạng A+ đến D, tỷ lệ open issues và rủi ro tập trung tác giả (Bus Factor).<br>
                4. <strong>Tổng hợp & Hỏi đáp:</strong> Đề xuất lộ trình cải tiến P0/P1/P2, hỏi đáp trực tiếp theo nội dung README và xuất báo cáo (.HTML, .CSV, .MD).
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ==============================================================
# HIỂN THỊ KẾT QUẢ
# ==============================================================
if st.session_state.agent_result:
    res = st.session_state.agent_result
    trajectory = res["trajectory"]
    repo = res["repo"]
    audit = res["audit"]
    health = res["health"]
    ap = res["action_plan"]
    briefing = res.get("dev_briefing", {})
    tech_signals = res.get("tech_signals", {})

    st.markdown(
        f"""
        <div class="repo-header-card">
            <a class="repo-name-link" href="{repo.html_url}" target="_blank">{repo.full_name}</a>
            <div style="font-size:13.5px; color:#334155; margin-top:4px;">{repo.description}</div>
            <div class="repo-meta-line">
                Ngôn ngữ: <strong>{repo.primary_language}</strong> ·
                Giấy phép: <strong>{repo.license_name}</strong> ·
                Nhánh: <strong>{repo.default_branch}</strong> ·
                Nguồn: <strong>{repo.data_source}</strong>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    is_rate_limited_web = "Rate Limited" in repo.data_source
    stars_display = "N/A" if (is_rate_limited_web and repo.stars == 0) else f"{repo.stars:,} Stars"
    stars_sub = (
        f"Giới hạn API 60/h · Forks: {repo.forks:,}"
        if (is_rate_limited_web and repo.stars == 0)
        else f"{repo.forks:,} Forks · {repo.primary_language}"
    )

    c1, c2, c3, c4 = st.columns(4)
    score_color = "#15803d" if health.health_score >= 75 else ("#b45309" if health.health_score >= 55 else "#b91c1c")
    with c1:
        st.markdown(
            f'<div class="metric-card" style="border-top:3px solid {score_color};"><div class="metric-label">Điểm sức khỏe</div>'
            f'<div class="metric-value" style="color:{score_color};">{health.health_score}/100 ({health.grade})</div>'
            f'<div class="metric-sub">{health.adoption_verdict}</div></div>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<div class="metric-card" style="border-top:3px solid #2563eb;"><div class="metric-label">Độ phổ biến</div>'
            f'<div class="metric-value">{stars_display}</div>'
            f'<div class="metric-sub">{stars_sub}</div></div>',
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f'<div class="metric-card" style="border-top:3px solid #0284c7;"><div class="metric-label">Bảo trì gần nhất</div>'
            f'<div class="metric-value">{audit.days_since_last_push} ngày trước</div>'
            f'<div class="metric-sub">{health.maintenance_status} · Bus Factor: {health.bus_factor_risk}</div></div>',
            unsafe_allow_html=True,
        )
    with c4:
        issue_sub = (
            f"{health.issue_per_1k_stars} issues / 1.000 stars"
            if repo.stars > 0
            else "Chưa có dữ liệu stars để tính tỷ lệ"
        )
        st.markdown(
            f'<div class="metric-card" style="border-top:3px solid #64748b;"><div class="metric-label">Open Issues</div>'
            f'<div class="metric-value">{repo.open_issues:,}</div>'
            f'<div class="metric-sub">{issue_sub}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    tab_verdict, tab_metrics, tab_commits, tab_readme, tab_chat, tab_export = st.tabs([
        "Tổng quan & Đánh giá",
        "Chỉ số & Ngôn ngữ",
        "Commits & Issues",
        "README & Tích hợp",
        "Hỏi đáp",
        "Xuất báo cáo",
    ])

    with tab_verdict:
        st.info(ap.executive_summary)
        col_v1, col_v2 = st.columns(2)
        with col_v1:
            with st.container(border=True):
                st.markdown("##### Điểm mạnh kỹ thuật")
                for s in audit.strengths:
                    st.write(f"- {s}")
                st.markdown("##### Rủi ro cần lưu ý")
                if audit.risks:
                    for r_item in audit.risks:
                        st.write(f"- {r_item}")
                else:
                    st.write("- Không ghi nhận rủi ro kỹ thuật rõ rệt ở thư mục gốc.")

        with col_v2:
            with st.container(border=True):
                st.markdown("##### Đề xuất cải tiến ưu tiên")
                for imp in ap.priority_improvements:
                    st.write(f"- {imp}")
                st.markdown("##### Pháp lý & Quản trị")
                for gov in ap.security_and_governance_notes:
                    st.write(f"- {gov}")

        exec_mode = res.get("execution_mode", "ReAct")
        with st.expander(f"Nhật ký suy luận Agent ({len(trajectory)} bước · {exec_mode})"):
            for step in trajectory:
                st.markdown(
                    f"""
                    <div class="step-row">
                        <div class="step-meta">Chu kỳ {step.iteration} · Tool: {step.action_tool}</div>
                        <div><strong>Thought:</strong> {step.thought}</div>
                        <div style="margin-top:4px;"><strong>Observation:</strong> {step.observation}</div>
                        <div style="margin-top:4px; color:#475569;"><strong>Reflection:</strong> {step.reflection}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with tab_metrics:
        chk = tech_signals.get("checklist", {})
        b_cols = st.columns(len(chk) or 1)
        for col, (label, ok) in zip(b_cols, chk.items()):
            with col:
                cls = "check-pill-ok" if ok else "check-pill-miss"
                status_txt = "Có" if ok else "Chưa có"
                st.markdown(f'<div class="{cls}">{label}: {status_txt}</div>', unsafe_allow_html=True)

        st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
        cm1, cm2 = st.columns(2)
        with cm1:
            with st.container(border=True):
                st.markdown("##### Điểm đánh giá 5 khía cạnh (/10)")
                cats = list(audit.aspect_scores.keys())
                vals = list(audit.aspect_scores.values())
                fig_radar = go.Figure(go.Scatterpolar(r=vals, theta=cats, fill="toself", line_color="#2563eb"))
                fig_radar.update_layout(
                    polar=dict(radialaxis=dict(visible=True, range=[0, 10])),
                    showlegend=False,
                    height=310,
                    paper_bgcolor="rgba(0,0,0,0)",
                    margin=dict(l=40, r=40, t=20, b=20),
                )
                st.plotly_chart(fig_radar, use_container_width=True)
        with cm2:
            with st.container(border=True):
                st.markdown("##### Phân bố ngôn ngữ lập trình (%)")
                lang_pct = tech_signals.get("language_pct", {})
                if lang_pct:
                    fig_lang = px.pie(names=list(lang_pct.keys()), values=list(lang_pct.values()), hole=0.5)
                    fig_lang.update_layout(height=310, paper_bgcolor="rgba(0,0,0,0)", margin=dict(l=20, r=20, t=20, b=20))
                    st.plotly_chart(fig_lang, use_container_width=True)
                else:
                    st.info("Ngôn ngữ được suy luận ở chế độ dự phòng; nhập GitHub Token để xem tỷ lệ byte chi tiết.")

    with tab_commits:
        cc1, cc2 = st.columns(2)
        with cc1:
            with st.container(border=True):
                st.markdown(f"##### {len(repo.recent_commits)} Commits gần nhất (Tác giả riêng biệt: {audit.unique_recent_authors})")
                if repo.recent_commits:
                    df_c = pd.DataFrame([{"SHA": c.sha, "Tác giả": c.author, "Ngày": c.date[:10], "Nội dung": c.message} for c in repo.recent_commits])
                    st.dataframe(df_c, use_container_width=True, hide_index=True)
                else:
                    st.info("Không có dữ liệu commit gần đây.")
        with cc2:
            with st.container(border=True):
                st.markdown(f"##### Open Issues gần nhất (Tổng open: {repo.open_issues:,})")
                if repo.recent_issues:
                    for iss in repo.recent_issues:
                        labels_str = " ".join([f"`{lb}`" for lb in iss.labels[:3]])
                        st.markdown(f"- **#{iss.number}** {iss.title} ({iss.comments} comments) {labels_str}")
                else:
                    st.info("Không ghi nhận open issue thuần trong 30 mục mới nhất.")

    with tab_readme:
        cr1, cr2 = st.columns(2)
        with cr1:
            with st.container(border=True):
                st.markdown(briefing.get("quickstart_guide", ""))
                st.markdown("##### Checklist trước khi tích hợp")
                st.markdown(briefing.get("integration_checklist", ""))
        with cr2:
            with st.container(border=True):
                st.markdown("##### Trích đoạn README.md")
                st.text_area("README.md", value=repo.readme_excerpt or "Repository chưa có file README.", height=340, label_visibility="collapsed")

    with tab_chat:
        q_cols = st.columns(3)
        quick_qs = [
            "Dự án này là gì?",
            "Có an toàn cho Production không?",
            "Điểm yếu cần cải thiện là gì?",
        ]
        for col, qq in zip(q_cols, quick_qs):
            with col:
                if st.button(qq, use_container_width=True, key=f"qq_{qq}"):
                    ans = answer_user_query(qq, repo=repo, audit=audit, health=health, action_plan=ap, api_key=api_key_input, model_name=model_choice)
                    st.session_state.chat_history.append({"user": qq, "ai": ans})
                    st.rerun()

        for ch in st.session_state.chat_history:
            st.markdown(f'<div class="chat-user-box">Bạn: {ch["user"]}</div>', unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown('<div class="chat-ai-label">AI Tech Lead</div>', unsafe_allow_html=True)
                st.markdown(ch["ai"])

        with st.form("chat_form", clear_on_submit=True):
            c_in, c_send = st.columns([5, 1])
            with c_in:
                user_msg = st.text_input(
                    "Đặt câu hỏi về repository này",
                    placeholder="VD: Dự án này là gì? hoặc Có an toàn cho Production không?",
                    label_visibility="collapsed",
                )
            with c_send:
                submitted = st.form_submit_button("Gửi", type="primary", use_container_width=True)
            if submitted and user_msg.strip():
                ans = answer_user_query(
                    user_msg.strip(),
                    repo=repo,
                    audit=audit,
                    health=health,
                    action_plan=ap,
                    api_key=api_key_input,
                    model_name=model_choice,
                )
                st.session_state.chat_history.append({"user": user_msg.strip(), "ai": ans})
                st.rerun()

    with tab_export:
        with st.container(border=True):
            st.markdown("##### Xuất báo cáo thẩm định kỹ thuật")
            report_md = generate_markdown_report(repo, audit, health, ap)
            report_html = generate_html_report(repo, audit, health, ap)
            safe_name = repo.name.replace(" ", "_")

            cd1, cd2, cd3 = st.columns(3)
            with cd1:
                st.download_button("Tải báo cáo HTML / In PDF", data=report_html, file_name=f"Audit_{safe_name}.html", mime="text/html", type="primary", use_container_width=True)
            with cd2:
                st.download_button("Tải dữ liệu CSV", data=report_md.encode("utf-8-sig"), file_name=f"Audit_{safe_name}.csv", mime="text/csv", use_container_width=True)
            with cd3:
                st.download_button("Tải báo cáo Markdown (.MD)", data=report_md, file_name=f"Audit_{safe_name}.md", mime="text/markdown", use_container_width=True)
