from core.models import RepoData, EngineeringAuditResult, RepoHealthResult


def calculate_repo_health_score(repo: RepoData, audit: EngineeringAuditResult) -> RepoHealthResult:
    """
    Công cụ toán học xác định (deterministic) tính điểm sức khỏe Repository (0–100),
    xếp hạng (A+ đến D), Bus Factor Risk và Khuyến nghị tích hợp.
    """
    scores = audit.aspect_scores
    # Trọng số: Hoạt động 25%, Kiểm thử & CI/CD 25%, Tài liệu 20%, Pháp lý & Quản trị 15%, Cộng đồng 15%
    weighted = (
        scores.get("Hoạt động (Activity)", 5.0) * 2.5
        + scores.get("Kiểm thử & CI/CD", 5.0) * 2.5
        + scores.get("Tài liệu (Docs)", 5.0) * 2.0
        + scores.get("Pháp lý & Quản trị", 5.0) * 1.5
        + scores.get("Cộng đồng", 5.0) * 1.5
    )

    if repo.is_archived:
        weighted = min(weighted, 38.0)

    health_score = round(min(100.0, max(0.0, weighted)), 1)

    if health_score >= 88:
        grade = "A+"
    elif health_score >= 78:
        grade = "A"
    elif health_score >= 65:
        grade = "B"
    elif health_score >= 50:
        grade = "C"
    else:
        grade = "D"

    if repo.is_archived:
        maintenance = "Archived (Đã ngừng bảo trì)"
    elif audit.days_since_last_push <= 30:
        maintenance = "Active (Bảo trì tích cực)"
    elif audit.days_since_last_push <= 120:
        maintenance = "Moderate (Cập nhật vừa phải)"
    else:
        maintenance = "Stale (Ít cập nhật)"

    if audit.unique_recent_authors >= 4 and audit.top_author_share_pct < 60:
        bus_factor = "Thấp"
    elif audit.unique_recent_authors >= 2 and audit.top_author_share_pct < 80:
        bus_factor = "Trung bình"
    else:
        bus_factor = "Cao"

    issue_per_1k = round((repo.open_issues / repo.stars) * 1000, 1) if repo.stars > 0 else 0.0

    if repo.is_archived or health_score < 50:
        verdict = "Rủi ro cao (Không khuyến nghị Production)"
    elif health_score >= 75 and audit.has_license and not repo.is_archived:
        verdict = "Production Ready (Khuyến nghị tích hợp)"
    else:
        verdict = "Cân nhắc kỹ (Phù hợp PoC / Cần kiểm tra thêm)"

    breakdown = {
        "Hoạt động (25%)": round(scores.get("Hoạt động (Activity)", 5.0) * 2.5, 1),
        "Kiểm thử & CI/CD (25%)": round(scores.get("Kiểm thử & CI/CD", 5.0) * 2.5, 1),
        "Tài liệu (20%)": round(scores.get("Tài liệu (Docs)", 5.0) * 2.0, 1),
        "Pháp lý & Quản trị (15%)": round(scores.get("Pháp lý & Quản trị", 5.0) * 1.5, 1),
        "Cộng đồng (15%)": round(scores.get("Cộng đồng", 5.0) * 1.5, 1),
    }

    ratio_note = (
        f"Tỷ lệ tồn đọng là {issue_per_1k} open issues/1k stars"
        if repo.stars > 0
        else f"Đang có {repo.open_issues:,} open issues"
    )
    rationale = (
        f"Tổng điểm đạt {health_score}/100 (Hạng {grade}). "
        f"{ratio_note}; rủi ro Bus Factor mức {bus_factor}."
    )

    return RepoHealthResult(
        health_score=health_score,
        grade=grade,
        maintenance_status=maintenance,
        adoption_verdict=verdict,
        bus_factor_risk=bus_factor,
        issue_per_1k_stars=issue_per_1k,
        score_breakdown=breakdown,
        verdict_rationale=rationale,
    )

