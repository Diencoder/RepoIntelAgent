from collections import Counter
from datetime import datetime, timezone
from typing import List
from core.models import RepoData, EngineeringAuditResult


def _days_since_iso(iso_str: str) -> int:
    if not iso_str:
        return 365
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        delta = datetime.now(timezone.utc) - dt
        return max(0, int(delta.days))
    except Exception:
        return 365


def audit_engineering_quality(repo: RepoData) -> EngineeringAuditResult:
    """
    Kiểm toán cấu trúc kỹ thuật, quy trình CI/CD, kiểm thử, tài liệu và vệ sinh commit của repository.
    """
    root_lower = {f.lower() for f in repo.root_files}

    has_readme = bool(repo.readme_excerpt.strip()) or any(f.startswith("readme") for f in root_lower)
    has_license = repo.license_name not in ("Chưa khai báo", "", "None") or any(f.startswith("license") for f in root_lower)
    has_tests = any(k in root_lower for k in ("tests", "test", "__tests__", "spec", "e2e_playwright", "pytest.ini", "vitest.config.ts"))
    has_ci_cd = ".github" in root_lower or any(k in root_lower for k in (".gitlab-ci.yml", ".circleci", "azure-pipelines.yml", "jenkinsfile"))
    has_docker = any("docker" in f for f in root_lower)
    has_packaging = any(
        f in root_lower
        for f in ("pyproject.toml", "setup.py", "requirements.txt", "package.json", "cargo.toml", "go.mod", "pom.xml", "build.gradle")
    )

    days_since_push = _days_since_iso(repo.pushed_at)

    # Phân tích tác giả & chuẩn commit từ các commit gần nhất
    commits = repo.recent_commits
    if commits:
        authors = [c.author for c in commits]
        counts = Counter(authors)
        unique_authors = len(counts)
        top_author_share = round((counts.most_common(1)[0][1] / len(commits)) * 100, 1)
        conv_prefixes = ("feat", "fix", "docs", "chore", "refactor", "test", "ci", "build", "perf", "style")
        conv_hits = sum(1 for c in commits if c.message.lower().startswith(conv_prefixes))
        conv_pct = round((conv_hits / len(commits)) * 100, 1)
    else:
        unique_authors = 0
        top_author_share = 100.0
        conv_pct = 0.0

    # Chấm điểm 5 khía cạnh kỹ thuật (/10)
    docs_score = 3.0
    if has_readme:
        docs_score += 3.5
        if len(repo.readme_excerpt) >= 800:
            docs_score += 2.0
    if repo.homepage:
        docs_score += 1.5
    docs_score = min(10.0, round(docs_score, 1))

    if repo.is_archived:
        activity_score = 1.5
    elif days_since_push <= 7:
        activity_score = 9.5
    elif days_since_push <= 30:
        activity_score = 8.2
    elif days_since_push <= 90:
        activity_score = 6.5
    elif days_since_push <= 180:
        activity_score = 4.5
    else:
        activity_score = 2.5

    testing_ci_score = 2.0 + (4.0 if has_tests else 0.0) + (3.0 if has_ci_cd else 0.0) + (1.0 if has_packaging else 0.0)
    testing_ci_score = min(10.0, round(testing_ci_score, 1))

    community_score = 2.5
    if repo.stars >= 10000:
        community_score += 4.5
    elif repo.stars >= 1000:
        community_score += 3.5
    elif repo.stars >= 100:
        community_score += 2.0
    else:
        community_score += 0.8
    if unique_authors >= 4:
        community_score += 3.0
    elif unique_authors >= 2:
        community_score += 1.8
    community_score = min(10.0, round(community_score, 1))

    governance_score = 2.0 + (4.5 if has_license else 0.0) + (2.0 if not repo.is_archived else 0.0) + (1.5 if conv_pct >= 40 else 0.5)
    governance_score = min(10.0, round(governance_score, 1))

    aspect_scores = {
        "Tài liệu (Docs)": docs_score,
        "Hoạt động (Activity)": activity_score,
        "Kiểm thử & CI/CD": testing_ci_score,
        "Cộng đồng": community_score,
        "Pháp lý & Quản trị": governance_score,
    }

    strengths: List[str] = []
    risks: List[str] = []

    if has_ci_cd:
        strengths.append("Có thiết lập quy trình CI/CD tự động (.github / pipeline).")
    else:
        risks.append("Chưa phát hiện cấu hình CI/CD tự động ở thư mục gốc.")

    if has_tests:
        strengths.append("Có cấu trúc thư mục/tệp kiểm thử tự động (tests).")
    else:
        risks.append("Chưa thấy thư mục kiểm thử (tests/) rõ ràng ở thư mục gốc.")

    if has_license:
        strengths.append(f"Khai báo giấy phép mã nguồn mở minh bạch ({repo.license_name}).")
    else:
        risks.append("Chưa khai báo giấy phép (LICENSE) — tiềm ẩn rủi ro pháp lý khi tái sử dụng.")

    if days_since_push <= 30 and not repo.is_archived:
        strengths.append(f"Dự án đang được duy trì tích cực (cập nhật code cách đây {days_since_push} ngày).")
    elif repo.is_archived:
        risks.append("Repository đã ở trạng thái Archived (ngừng phát triển chính thức).")
    elif days_since_push > 180:
        risks.append(f"Không có commit mới trong {days_since_push} ngày gần nhất — dấu hiệu ít được bảo trì.")

    if has_packaging:
        strengths.append("Có tệp quản lý phụ thuộc & đóng gói chuẩn (pyproject.toml / package.json / requirements).")
    if unique_authors >= 3:
        strengths.append(f"Có sự tham gia từ nhiều tác giả gần đây ({unique_authors} contributors trong {len(commits)} commits).")
    elif commits and top_author_share >= 80.0:
        risks.append(f"Tập trung vào 1 tác giả chính ({top_author_share}% trong các commit gần nhất) — cần lưu ý Bus Factor.")

    summary = (
        f"Kiểm toán ghi nhận {len(strengths)} điểm mạnh và {len(risks)} rủi ro kỹ thuật. "
        f"Mức độ sẵn sàng CI/CD & Test đạt {testing_ci_score}/10, Tài liệu đạt {docs_score}/10."
    )

    return EngineeringAuditResult(
        has_readme=has_readme,
        has_license=has_license,
        has_tests=has_tests,
        has_ci_cd=has_ci_cd,
        has_docker=has_docker,
        has_packaging=has_packaging,
        days_since_last_push=days_since_push,
        unique_recent_authors=unique_authors,
        top_author_share_pct=top_author_share,
        conventional_commit_pct=conv_pct,
        aspect_scores=aspect_scores,
        strengths=strengths,
        risks=risks,
        audit_summary=summary,
    )

