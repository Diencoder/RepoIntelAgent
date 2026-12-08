from pydantic import BaseModel, Field
from typing import List, Dict, Optional


class CommitItem(BaseModel):
    sha: str = Field(..., description="Mã commit rút gọn")
    author: str = Field("Unknown", description="Tác giả commit")
    date: str = Field("", description="Thời gian commit (ISO)")
    message: str = Field("", description="Nội dung commit message")


class IssueItem(BaseModel):
    number: int = Field(..., description="Số thứ tự Issue")
    title: str = Field(..., description="Tiêu đề Issue")
    state: str = Field("open", description="Trạng thái")
    comments: int = Field(0, description="Số bình luận")
    created_at: str = Field("", description="Ngày tạo")
    labels: List[str] = Field(default_factory=list, description="Nhãn phân loại")


class RepoData(BaseModel):
    full_name: str = Field(..., description="owner/repo")
    name: str = Field(..., description="Tên repository")
    owner: str = Field(..., description="Chủ sở hữu / Tổ chức")
    html_url: str = Field(..., description="Đường dẫn GitHub")
    description: str = Field("", description="Mô tả ngắn của dự án")
    homepage: str = Field("", description="Trang chủ tài liệu")
    primary_language: str = Field("Unknown", description="Ngôn ngữ chính")
    languages: Dict[str, int] = Field(default_factory=dict, description="Thống kê bytes theo ngôn ngữ")
    stars: int = Field(0, description="Số lượng Stars")
    forks: int = Field(0, description="Số lượng Forks")
    watchers: int = Field(0, description="Số người theo dõi")
    open_issues: int = Field(0, description="Số lượng Open Issues/PRs")
    license_name: str = Field("Chưa khai báo", description="Giấy phép mã nguồn mở")
    default_branch: str = Field("main", description="Nhánh mặc định")
    topics: List[str] = Field(default_factory=list, description="Từ khóa chủ đề")
    created_at: str = Field("", description="Ngày khởi tạo")
    updated_at: str = Field("", description="Lần cập nhật metadata gần nhất")
    pushed_at: str = Field("", description="Lần push code gần nhất")
    size_kb: int = Field(0, description="Dung lượng repo (KB)")
    is_archived: bool = Field(False, description="Repo đã lưu trữ hay chưa")
    root_files: List[str] = Field(default_factory=list, description="Danh sách file/thư mục gốc")
    readme_excerpt: str = Field("", description="Trích đoạn nội dung README.md")
    recent_commits: List[CommitItem] = Field(default_factory=list, description="Danh sách commit gần nhất")
    recent_issues: List[IssueItem] = Field(default_factory=list, description="Danh sách open issues gần nhất")
    data_source: str = Field("GitHub Live API", description="Nguồn dữ liệu thực tế")


class EngineeringAuditResult(BaseModel):
    has_readme: bool = False
    has_license: bool = False
    has_tests: bool = False
    has_ci_cd: bool = False
    has_docker: bool = False
    has_packaging: bool = False
    days_since_last_push: int = 0
    unique_recent_authors: int = 0
    top_author_share_pct: float = 0.0
    conventional_commit_pct: float = 0.0
    aspect_scores: Dict[str, float] = Field(default_factory=dict, description="Điểm 5 khía cạnh kỹ thuật (/10)")
    strengths: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    audit_summary: str = ""


class RepoHealthResult(BaseModel):
    health_score: float = Field(..., description="Điểm sức khỏe tổng hợp (0-100)")
    grade: str = Field(..., description="Xếp hạng A+, A, B, C, D")
    maintenance_status: str = Field(..., description="Trạng thái bảo trì (Active, Moderate, Stale, Archived)")
    adoption_verdict: str = Field(..., description="Khuyến nghị sử dụng (Production Ready, Cân nhắc kỹ, Rủi ro cao)")
    bus_factor_risk: str = Field(..., description="Mức rủi ro phụ thuộc cá nhân (Thấp, Trung bình, Cao)")
    issue_per_1k_stars: float = Field(0.0, description="Tỷ lệ Open Issues trên mỗi 1.000 Stars")
    score_breakdown: Dict[str, float] = Field(default_factory=dict)
    verdict_rationale: str = ""


class AuditActionPlan(BaseModel):
    executive_summary: str
    adoption_recommendation: str
    priority_improvements: List[str]
    security_and_governance_notes: List[str]
    onboarding_steps: List[str]
    ideal_use_cases: List[str]
