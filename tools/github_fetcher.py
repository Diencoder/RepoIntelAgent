import base64
import json
import re
import time
import xml.etree.ElementTree as ET
from typing import Dict, Any, List, Optional, Tuple
import requests
from bs4 import BeautifulSoup

from config import PRESETS_FILE, GITHUB_TOKEN
from core.models import RepoData, CommitItem, IssueItem

GITHUB_API_BASE = "https://api.github.com"
_REPO_CACHE: Dict[Tuple[str, bool], Tuple[float, RepoData]] = {}
_CACHE_TTL_SECONDS = 600


def load_presets() -> List[Dict[str, Any]]:
    """Tải danh sách các repository mẫu từ data/presets.json."""
    if PRESETS_FILE.exists():
        try:
            with open(PRESETS_FILE, "r", encoding="utf-8") as f:
                return json.load(f).get("presets", [])
        except Exception as e:
            print(f"Error loading presets: {e}")
    return []


def _repo_from_dict(item: Dict[str, Any]) -> RepoData:
    commits = [CommitItem(**c) for c in item.get("recent_commits", [])]
    issues = [IssueItem(**i) for i in item.get("recent_issues", [])]
    data = {k: v for k, v in item.items() if k not in ("recent_commits", "recent_issues")}
    return RepoData(**data, recent_commits=commits, recent_issues=issues)


def get_preset_by_name(full_name: str) -> Optional[RepoData]:
    target = full_name.strip().lower()
    for item in load_presets():
        if item.get("full_name", "").lower() == target or item.get("name", "").lower() == target:
            return _repo_from_dict(item)
    return None


def parse_github_target(target: str) -> Tuple[str, str]:
    """Chuẩn hóa URL GitHub hoặc chuỗi owner/repo thành cặp (owner, repo)."""
    cleaned = target.strip().rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]

    url_match = re.search(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)", cleaned)
    if url_match:
        return url_match.group(1), url_match.group(2)

    short_match = re.match(r"^([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)$", cleaned)
    if short_match:
        return short_match.group(1), short_match.group(2)

    raise ValueError(
        f"Định dạng repository '{target}' chưa hợp lệ. Vui lòng nhập URL GitHub (VD: https://github.com/streamlit/streamlit) hoặc 'owner/repo'."
    )


def _github_headers(token: Optional[str] = None) -> Dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "RepoIntelAgent/1.0",
    }
    effective_token = (token or GITHUB_TOKEN or "").strip()
    if effective_token:
        headers["Authorization"] = f"Bearer {effective_token}"
    return headers


def _safe_get_json(url: str, headers: Dict[str, str], timeout: int = 10) -> Any:
    resp = requests.get(url, headers=headers, timeout=timeout)
    if resp.status_code == 200:
        return resp.json()
    return None


def _fetch_commits_from_atom(full_name: str, timeout: int = 10) -> List[CommitItem]:
    """Lấy tối đa 15 commit gần nhất từ Atom feed công khai của GitHub (không tốn API quota)."""
    commits: List[CommitItem] = []
    try:
        resp = requests.get(f"https://github.com/{full_name}/commits.atom", timeout=timeout, headers={"User-Agent": "RepoIntelAgent/1.0"})
        if resp.status_code != 200:
            return commits
        root = ET.fromstring(resp.text)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        for entry in root.findall("atom:entry", ns)[:15]:
            id_text = (entry.findtext("atom:id", "", ns) or "").strip()
            sha = id_text.split("/")[-1][:7] if "/" in id_text else ""
            title = (entry.findtext("atom:title", "", ns) or "").strip()[:140]
            updated = (entry.findtext("atom:updated", "", ns) or "").strip()
            author_el = entry.find("atom:author", ns)
            author = (author_el.findtext("atom:name", "Unknown", ns) if author_el is not None else "Unknown") or "Unknown"
            commits.append(CommitItem(sha=sha, author=author, date=updated, message=title))
    except Exception:
        pass
    return commits


def _parse_compact_count(text: str) -> int:
    m = re.search(r"([\d.,]+)\s*([kKmM]?)", text or "")
    if not m:
        return 0
    num = float(m.group(1).replace(",", ""))
    suffix = m.group(2).lower()
    if suffix == "k":
        return int(num * 1000)
    if suffix == "m":
        return int(num * 1_000_000)
    return int(num)


def _fetch_from_public_web(owner: str, repo_name: str, timeout: int = 10) -> Optional[RepoData]:
    """Fallback nhẹ đọc trang public GitHub + Atom feed + raw README khi GitHub REST API chạm giới hạn 60 req/giờ."""
    full_name = f"{owner}/{repo_name}"
    try:
        page_resp = requests.get(
            f"https://github.com/{full_name}",
            timeout=timeout,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if page_resp.status_code != 200:
            return None
        soup = BeautifulSoup(page_resp.text, "html.parser")
        meta_desc = soup.find("meta", attrs={"name": "description"})
        description = (meta_desc.get("content", "") if meta_desc else "").strip()
        if description.startswith("Contribute to ") and "creating an account on GitHub" in description:
            description = ""
        elif " - GitHub - " in description:
            description = description.split(" - GitHub - ")[0].strip()

        root_files: List[str] = []
        seen = set()
        for a in soup.find_all("a", class_="Link--primary"):
            href = a.get("href", "")
            if href.startswith(f"/{full_name}/"):
                txt = a.get_text(strip=True).split("/")[0]
                if txt and txt not in seen:
                    seen.add(txt)
                    root_files.append(txt)

        forks_el = soup.find("a", href=re.compile(re.escape(f"/{full_name}/forks") + "$"))
        forks = _parse_compact_count(forks_el.get_text(" ", strip=True) if forks_el else "0")

        issues_el = soup.find("a", href=re.compile(re.escape(f"/{full_name}/issues") + "$"))
        open_issues = _parse_compact_count(issues_el.get_text(" ", strip=True) if issues_el else "0")

        readme_excerpt = ""
        for fname in ("README.md", "readme.md", "README.rst"):
            rm = requests.get(f"https://raw.githubusercontent.com/{full_name}/HEAD/{fname}", timeout=8)
            if rm.status_code == 200 and rm.text.strip():
                readme_excerpt = rm.text[:5000]
                break

        if not readme_excerpt:
            art = soup.select_one("article.markdown-body")
            if art:
                readme_excerpt = art.get_text("\n", strip=True)[:5000]

        root_lower = {f.lower() for f in root_files}
        inferred_lang = "Unknown"
        if any(f in root_lower for f in ("pyproject.toml", "requirements.txt", "setup.py", "app.py")):
            inferred_lang = "Python"
        elif any(f in root_lower for f in ("package.json", "tsconfig.json")):
            inferred_lang = "TypeScript / JavaScript"
        elif "go.mod" in root_lower:
            inferred_lang = "Go"
        elif "cargo.toml" in root_lower:
            inferred_lang = "Rust"
        elif "pom.xml" in root_lower or "build.gradle" in root_lower:
            inferred_lang = "Java"

        commits = _fetch_commits_from_atom(full_name, timeout=timeout)
        pushed_at = commits[0].date if commits else ""
        has_lic = any(f.lower().startswith("license") for f in root_files)

        return RepoData(
            full_name=full_name,
            name=repo_name,
            owner=owner,
            html_url=f"https://github.com/{full_name}",
            description=description or "Repository công khai trên GitHub.",
            primary_language=inferred_lang,
            stars=0,
            forks=forks,
            open_issues=open_issues,
            license_name="Detected in repo" if has_lic else "Chưa khai báo",
            pushed_at=pushed_at,
            root_files=root_files,
            readme_excerpt=readme_excerpt,
            recent_commits=commits,
            recent_issues=[],
            data_source="GitHub Public Web + Atom Fallback (API Rate Limited)",
        )
    except Exception:
        return None


def fetch_github_repository(
    target: str,
    github_token: Optional[str] = None,
    force_offline: bool = False,
) -> RepoData:
    """
    Thu thập dữ liệu thật từ GitHub REST API cho bất kỳ repository công khai nào.
    Có cache 10 phút và fallback sang Atom feed / trang public hoặc preset khi chạm giới hạn rate-limit.
    """
    owner, repo_name = parse_github_target(target)
    full_name = f"{owner}/{repo_name}"

    if force_offline:
        preset = get_preset_by_name(full_name)
        if preset:
            return preset
        raise RuntimeError(f"Chế độ offline không có sẵn dữ liệu mẫu cho '{full_name}'.")

    has_token = bool((github_token or GITHUB_TOKEN or "").strip())
    cache_key = (full_name.lower(), has_token)
    cached = _REPO_CACHE.get(cache_key)
    if cached and (time.time() - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1]

    headers = _github_headers(github_token)
    repo_url = f"{GITHUB_API_BASE}/repos/{owner}/{repo_name}"

    try:
        meta_resp = requests.get(repo_url, headers=headers, timeout=10)
    except requests.RequestException as exc:
        preset = get_preset_by_name(full_name)
        if preset:
            preset.data_source = f"Offline Fallback (Lỗi mạng: {exc.__class__.__name__})"
            return preset
        raise RuntimeError(f"Không thể kết nối GitHub API: {exc}") from exc

    if meta_resp.status_code == 404:
        raise ValueError(f"Không tìm thấy repository '{full_name}' trên GitHub (404). Hãy kiểm tra lại đường dẫn hoặc quyền truy cập public.")

    if meta_resp.status_code in (403, 429):
        preset = get_preset_by_name(full_name)
        if preset:
            preset.data_source = "Offline Fallback (GitHub API Rate Limit)"
            return preset
        web_repo = _fetch_from_public_web(owner, repo_name)
        if web_repo:
            _REPO_CACHE[cache_key] = (time.time(), web_repo)
            return web_repo
        raise RuntimeError(
            "GitHub API đã chạm giới hạn truy vấn (Rate Limit 60 req/giờ cho IP chưa xác thực). "
            "Hãy đợi vài phút hoặc nhập GitHub Token tùy chọn ở Sidebar."
        )

    if meta_resp.status_code != 200:
        raise RuntimeError(f"GitHub API trả về mã lỗi HTTP {meta_resp.status_code}.")

    meta = meta_resp.json()
    resolved_full = meta.get("full_name", full_name)

    # Lấy song song/tuần tự các endpoint nhẹ: languages, root contents, 15 commits gần nhất, 10 issues, README
    languages_data = _safe_get_json(f"{GITHUB_API_BASE}/repos/{resolved_full}/languages", headers) or {}
    contents_data = _safe_get_json(f"{GITHUB_API_BASE}/repos/{resolved_full}/contents", headers) or []
    commits_data = _safe_get_json(f"{GITHUB_API_BASE}/repos/{resolved_full}/commits?per_page=15", headers) or []
    issues_data = _safe_get_json(f"{GITHUB_API_BASE}/repos/{resolved_full}/issues?state=open&per_page=30", headers) or []
    readme_data = _safe_get_json(f"{GITHUB_API_BASE}/repos/{resolved_full}/readme", headers) or {}

    root_files = [item.get("name", "") for item in contents_data if isinstance(item, dict) and item.get("name")]

    commits: List[CommitItem] = []
    for c in commits_data:
        if not isinstance(c, dict):
            continue
        commit_obj = c.get("commit", {})
        author_obj = commit_obj.get("author", {}) or {}
        gh_author = (c.get("author") or {}).get("login")
        commits.append(
            CommitItem(
                sha=(c.get("sha") or "")[:7],
                author=gh_author or author_obj.get("name") or "Unknown",
                date=author_obj.get("date") or "",
                message=(commit_obj.get("message") or "").splitlines()[0][:140],
            )
        )

    if not commits:
        commits = _fetch_commits_from_atom(resolved_full)

    issues: List[IssueItem] = []
    for iss in issues_data:
        if not isinstance(iss, dict) or "pull_request" in iss:
            continue
        issues.append(
            IssueItem(
                number=int(iss.get("number", 0)),
                title=iss.get("title", "")[:140],
                state=iss.get("state", "open"),
                comments=int(iss.get("comments", 0)),
                created_at=iss.get("created_at", ""),
                labels=[lb.get("name", "") for lb in iss.get("labels", []) if isinstance(lb, dict)],
            )
        )
        if len(issues) >= 10:
            break

    readme_excerpt = ""
    raw_b64 = readme_data.get("content", "") if isinstance(readme_data, dict) else ""
    if raw_b64:
        try:
            decoded = base64.b64decode(raw_b64).decode("utf-8", errors="ignore")
            readme_excerpt = decoded[:4000]
        except Exception:
            readme_excerpt = ""

    license_info = meta.get("license") or {}
    license_name = license_info.get("spdx_id") or license_info.get("name") or "Chưa khai báo"
    if license_name == "NOASSERTION":
        license_name = license_info.get("name") or "Custom License"

    result_repo = RepoData(
        full_name=resolved_full,
        name=meta.get("name", repo_name),
        owner=(meta.get("owner") or {}).get("login", owner),
        html_url=meta.get("html_url", f"https://github.com/{resolved_full}"),
        description=meta.get("description") or "Chưa có mô tả dự án.",
        homepage=meta.get("homepage") or "",
        primary_language=meta.get("language") or (next(iter(languages_data.keys()), "Unknown")),
        languages=languages_data if isinstance(languages_data, dict) else {},
        stars=int(meta.get("stargazers_count", 0)),
        forks=int(meta.get("forks_count", 0)),
        watchers=int(meta.get("subscribers_count", meta.get("watchers_count", 0))),
        open_issues=int(meta.get("open_issues_count", 0)),
        license_name=license_name,
        default_branch=meta.get("default_branch", "main"),
        topics=meta.get("topics") or [],
        created_at=meta.get("created_at", ""),
        updated_at=meta.get("updated_at", ""),
        pushed_at=meta.get("pushed_at", ""),
        size_kb=int(meta.get("size", 0)),
        is_archived=bool(meta.get("archived", False)),
        root_files=root_files,
        readme_excerpt=readme_excerpt,
        recent_commits=commits,
        recent_issues=issues,
        data_source="GitHub Live REST API",
    )
    _REPO_CACHE[cache_key] = (time.time(), result_repo)
    return result_repo

