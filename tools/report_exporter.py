from datetime import datetime
from core.models import RepoData, EngineeringAuditResult, RepoHealthResult, AuditActionPlan


def generate_markdown_report(
    repo: RepoData,
    audit: EngineeringAuditResult,
    health: RepoHealthResult,
    action_plan: AuditActionPlan,
) -> str:
    """Tạo báo cáo thẩm định GitHub Repository dạng Markdown tiêu chuẩn."""
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    strengths_md = "\n".join([f"- ✅ {s}" for s in audit.strengths]) or "- Chưa ghi nhận"
    risks_md = "\n".join([f"- ⚠️ {r}" for r in audit.risks]) or "- Không phát hiện rủi ro nghiêm trọng"
    improvements_md = "\n".join([f"- 🛠️ {p}" for p in action_plan.priority_improvements])
    governance_md = "\n".join([f"- 🛡️ {g}" for g in action_plan.security_and_governance_notes])

    return f"""# BÁO CÁO THẨM ĐỊNH KỸ THUẬT GITHUB REPOSITORY
**Hệ thống:** RepoIntelAgent (GitHub Repository Auditor AI)  
**Thời gian lập báo cáo:** {now_str}  
**Repository:** [{repo.full_name}]({repo.html_url})  
**Nguồn dữ liệu:** {repo.data_source}  

---

## 1. KẾT LUẬN TỔNG QUAN (EXECUTIVE VERDICT)
{action_plan.executive_summary}

- **Điểm sức khỏe tổng hợp:** `{health.health_score}/100` (**Hạng {health.grade}**)
- **Khuyến nghị tích hợp:** `{action_plan.adoption_recommendation}`
- **Trạng thái bảo trì:** {health.maintenance_status}
- **Rủi ro Bus Factor:** {health.bus_factor_risk}

---

## 2. HỒ SƠ CHỈ SỐ REPOSITORY
- **Ngôn ngữ chính:** `{repo.primary_language}`
- **Stars:** `{repo.stars:,}` | **Forks:** `{repo.forks:,}` | **Open Issues:** `{repo.open_issues:,}`
- **Giấy phép (License):** `{repo.license_name}`
- **Lần push code gần nhất:** `{repo.pushed_at}` (cách đây `{audit.days_since_last_push}` ngày)

---

## 3. KIỂM TOÁN KỸ THUẬT (ENGINEERING AUDIT)
- **README:** `{'Có' if audit.has_readme else 'Không'}` | **License:** `{'Có' if audit.has_license else 'Không'}` | **Tests:** `{'Có' if audit.has_tests else 'Không'}` | **CI/CD:** `{'Có' if audit.has_ci_cd else 'Không'}` | **Docker:** `{'Có' if audit.has_docker else 'Không'}`

### Điểm mạnh nổi bật
{strengths_md}

### Rủi ro cần lưu ý
{risks_md}

---

## 4. LỘ TRÌNH CẢI TIẾN & QUẢN TRỊ RỦI RO
### Đề xuất ưu tiên
{improvements_md}

### Lưu ý pháp lý & vận hành
{governance_md}

---
*Báo cáo được tạo tự động bởi hệ thống RepoIntelAgent.*
""".strip()


def generate_html_report(
    repo: RepoData,
    audit: EngineeringAuditResult,
    health: RepoHealthResult,
    action_plan: AuditActionPlan,
) -> str:
    """Tạo báo cáo HTML in ấn chuyên nghiệp (Print / PDF Ready)."""
    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    strengths_html = "".join([f"<li>✅ {s}</li>" for s in audit.strengths])
    risks_html = "".join([f"<li>⚠️ {r}</li>" for r in audit.risks]) or "<li>Không có rủi ro nghiêm trọng</li>"
    imp_html = "".join([f"<li>🛠️ {p}</li>" for p in action_plan.priority_improvements])
    gov_html = "".join([f"<li>🛡️ {g}</li>" for g in action_plan.security_and_governance_notes])

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>Báo Cáo Thẩm Định GitHub - {repo.full_name}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #0f172a; background: #f8fafc; margin: 0; padding: 28px; font-size: 14px; line-height: 1.6; }}
        .container {{ max-width: 900px; margin: 0 auto; background: #fff; padding: 36px; border-radius: 10px; box-shadow: 0 4px 18px rgba(0,0,0,0.06); }}
        .header {{ border-bottom: 2px solid #e2e8f0; padding-bottom: 16px; margin-bottom: 24px; display: flex; justify-content: space-between; align-items: center; }}
        .callout {{ background: #eff6ff; border-left: 4px solid #2563eb; padding: 14px 18px; border-radius: 0 8px 8px 0; margin-bottom: 22px; }}
        .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-bottom: 20px; }}
        .card {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; }}
        .card-title {{ font-weight: 700; color: #1e3a8a; margin-bottom: 10px; }}
        .print-btn {{ background: #2563eb; color: #fff; border: none; padding: 9px 18px; border-radius: 6px; cursor: pointer; font-weight: 600; }}
        @media print {{ body {{ background: #fff; padding: 0; }} .container {{ box-shadow: none; }} .no-print {{ display: none; }} }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <h1 style="margin:0 0 4px 0; font-size:22px;">🔍 BÁO CÁO THẨM ĐỊNH GITHUB REPOSITORY</h1>
                <div style="color:#64748b; font-size:13px;">RepoIntelAgent | Ngày xuất: {now_str} | Nguồn: {repo.data_source}</div>
            </div>
            <div class="no-print"><button class="print-btn" onclick="window.print()">🖨️ In / Lưu PDF</button></div>
        </div>
        <div class="callout">
            <strong>KẾT LUẬN ({health.health_score}/100 - Hạng {health.grade}): {action_plan.adoption_recommendation}</strong>
            <p style="margin:6px 0 0 0;">{action_plan.executive_summary}</p>
        </div>
        <div class="grid">
            <div class="card">
                <div class="card-title">📦 THÔNG SỐ REPOSITORY</div>
                <div><strong>Repo:</strong> {repo.full_name}</div>
                <div><strong>Ngôn ngữ chính:</strong> {repo.primary_language}</div>
                <div><strong>Stars / Forks:</strong> {repo.stars:,} / {repo.forks:,}</div>
                <div><strong>Open Issues:</strong> {repo.open_issues:,} | <strong>License:</strong> {repo.license_name}</div>
            </div>
            <div class="card">
                <div class="card-title">🛡️ ĐÁNH GIÁ BẢO TRÌ</div>
                <div><strong>Trạng thái:</strong> {health.maintenance_status}</div>
                <div><strong>Push gần nhất:</strong> cách đây {audit.days_since_last_push} ngày</div>
                <div><strong>Bus Factor Risk:</strong> {health.bus_factor_risk}</div>
                <div><strong>CI/CD & Tests:</strong> {'Có' if audit.has_ci_cd else 'Chưa'} / {'Có' if audit.has_tests else 'Chưa'}</div>
            </div>
        </div>
        <div class="grid">
            <div class="card"><div class="card-title">✅ ĐIỂM MẠNH KỸ THUẬT</div><ul style="padding-left:18px;margin:0;">{strengths_html}</ul></div>
            <div class="card"><div class="card-title">⚠️ RỦI RO PHÁT HIỆN</div><ul style="padding-left:18px;margin:0;">{risks_html}</ul></div>
        </div>
        <div class="grid">
            <div class="card"><div class="card-title">🛠️ ĐỀ XUẤT CẢI TIẾN ƯU TIÊN</div><ul style="padding-left:18px;margin:0;">{imp_html}</ul></div>
            <div class="card"><div class="card-title">📜 LƯU Ý PHÁP LÝ & QUẢN TRỊ</div><ul style="padding-left:18px;margin:0;">{gov_html}</ul></div>
        </div>
        <div style="text-align:center;color:#94a3b8;font-size:12px;margin-top:20px;">Khởi tạo tự động bởi Hệ thống RepoIntelAgent</div>
    </div>
</body>
</html>""".strip()
