# RepoIntelAgent: Hệ thống Agentic AI Tự chủ Thẩm định Chất lượng và Rủi ro Mã nguồn GitHub Repository

*(RepoIntelAgent: An Autonomous Agentic AI System for GitHub Repository Technical Due-Diligence and Risk Auditing)*

> **Báo cáo Dự án Môn học — Nhiệm vụ 15:** Triển khai một dự án thực tế về Agentic AI  
> **Sinh viên thực hiện:** [Họ và tên sinh viên] — **MSSV:** [MSSV] — **Lớp:** [Tên lớp]  
> **Giảng viên hướng dẫn:** [Tên giảng viên]  
> **Nền tảng kỹ thuật:** Python `3.12.14`, Google GenAI SDK (`google-genai 3.8.0`, mặc định `gemini-3.5-flash-lite`), GitHub REST API, Pydantic v2 (`2.14.4`), Streamlit (`1.68.0`), Plotly (`7.2.0`)

---

## Tóm tắt (Abstract)

Trong quy trình phát triển phần mềm hiện đại, việc tái sử dụng các thư viện và dự án mã nguồn mở trên GitHub đặt ra nhu cầu cấp thiết về thẩm định kỹ thuật (*Technical Due-Diligence*). Đánh giá cảm tính dựa trên số lượng *Stars* thường bỏ qua các rủi ro tiềm ẩn như ngừng bảo trì, thiếu kiểm thử tự động, thiếu quy trình CI/CD, rủi ro phụ thuộc nhân sự (*Bus Factor*) hoặc thiếu giấy phép mã nguồn mở. Báo cáo này trình bày thiết kế, cài đặt và kết quả thực nghiệm của **RepoIntelAgent** — một hệ thống **Agentic AI** vận hành theo vòng lặp **ReAct** (*Reasoning + Acting*, Yao et al., 2022) kết hợp **Gemini Function Calling** và công cụ chấm điểm toán học xác định (*deterministic*). Hệ thống kết nối trực tiếp **GitHub REST API** (kèm cơ chế dự phòng đa tầng qua trang web công khai và `commits.atom`) để thu thập dữ liệu thời gian thực từ bất kỳ repository công khai nào, kiểm toán 6 tiêu chí hạ tầng kỹ thuật và tính điểm sức khỏe trên thang `0–100`. Kết quả thực nghiệm cho thấy hệ thống đạt `8/8` ca kiểm thử đơn vị và tích hợp; trong thực nghiệm đối chứng trực tiếp trên giao diện, hệ thống phân biệt rõ ràng giữa framework chuẩn Production (`tiangolo/fastapi`: `93.0/100 — Hạng A+`) và đồ án ngừng bảo trì (`shivaluma/Shop-nodejs-express-mongoose`: `46.0/100 — Hạng D`, thực thi `7` bước **Gemini Function Calling** có quan sát hành vi tự sửa thứ tự gọi công cụ).

**Từ khóa:** Agentic AI, ReAct Loop, Gemini Function Calling, Technical Due-Diligence, GitHub REST API, Software Health Scoring.

---

## Mục lục
1. [Đặt vấn đề và Mục tiêu nghiên cứu](#1-đặt-vấn-đề-và-mục-tiêu-nghiên-cứu)
2. [Cơ sở lý thuyết và Kiến trúc hệ thống](#2-cơ-sở-lý-thuyết-và-kiến-trúc-hệ-thống)
3. [Thiết kế chi tiết và Mô hình toán học](#3-thiết-kế-chi-tiết-và-mô-hình-toán-học)
4. [Thực nghiệm, Kiểm thử và Ảnh chụp Live Test](#4-thực-nghiệm-kiểm-thử-và-ảnh-chụp-live-test)
5. [Đánh giá hạn chế, Kết luận và Hướng phát triển](#5-đánh-giá-hạn-chế-kết-luận-và-hướng-phát-triển)
6. [Hướng dẫn cài đặt và Tài liệu tham khảo](#6-hướng-dẫn-cài-đặt-và-tài-liệu-tham-khảo)

---

## 1. Đặt vấn đề và Mục tiêu nghiên cứu

### 1.1. Bối cảnh thực tế
Khi lựa chọn một repository mã nguồn mở để tích hợp vào hệ thống sản xuất (*Production*) hoặc làm nền tảng nghiên cứu, kỹ sư phần mềm thường gặp ba vấn đề chính:
1. **Nhiễu tín hiệu phổ biến (*Popularity Bias*):** Chỉ số *Stars* phản ánh mức độ quan tâm lịch sử nhưng không đảm bảo trạng thái bảo trì hiện tại, độ phủ kiểm thử hay tính minh bạch pháp lý (`LICENSE`).
2. **Chi phí kiểm tra thủ công cao:** Để thẩm định một repository đúng chuẩn, người đánh giá phải kiểm tra chéo nhiều thành phần rời rạc: cấu trúc thư mục gốc, lịch sử commit, tỷ lệ tồn đọng *open issues*, phân bố ngôn ngữ, sự tập trung tác giả (*Bus Factor*) và nội dung `README.md`.
3. **Giới hạn của LLM Chatbot đơn thuần:** Nếu chỉ dán câu hỏi vào mô hình ngôn ngữ lớn (LLM) thông thường, mô hình không truy xuất được trạng thái hiện tại của repository, dễ phát sinh ảo giác số học khi chấm điểm và không có cơ chế tự phản tư (*self-correction*).

### 1.2. Mục tiêu của RepoIntelAgent
1. Xây dựng hệ thống **Agentic AI** tự chủ tiếp nhận bất kỳ đường dẫn GitHub công khai nào (`https://github.com/owner/repo` hoặc `owner/repo`) và truy xuất dữ liệu thật qua **GitHub REST API**.
2. Áp dụng **Gemini Function Calling** cho phép LLM tự quyết định thứ tự gọi công cụ, nhận phản hồi có cấu trúc và tự điều chỉnh nếu thiếu dữ liệu tiên quyết; đồng thời duy trì cơ chế dự phòng (*fallback*) xác định khi chạy ngoại tuyến.
3. Tách riêng toàn bộ phép toán chấm điểm sang mô-đun Python xác định (`tools/health_calculator.py`) để loại bỏ sai số tính nhẩm của LLM.
4. Cung cấp giao diện phân tích trực quan, trợ lý hỏi đáp bám sát nội dung `README.md` và bộ xuất báo cáo đa định dạng (`.html`, `.csv`, `.md`).

---

## 2. Cơ sở lý thuyết và Kiến trúc hệ thống

### 2.1. So sánh LLM Chatbot truyền thống và Agentic AI

| Tiêu chí khoa học | LLM Chatbot truyền thống | Hệ thống Agentic AI (`RepoIntelAgent`) |
|---|---|---|
| **Cơ chế suy luận** | Một lượt (*Single-turn Prompt–Response*) | Vòng lặp **ReAct** đa bước ($\text{Thought} \rightarrow \text{Action} \rightarrow \text{Observation} \rightarrow \text{Reflection}$) |
| **Điều phối công cụ** | Không gọi hàm ngoài | **6 công cụ chuyên biệt** đăng ký qua `FunctionDeclaration` (`Gemini Function Calling`) |
| **Xử lý lỗi & Tự sửa** | Không có phản hồi môi trường | Kiểm tra điều kiện tiên quyết tại `_execute_tool_call`; trả lỗi để LLM tự sửa thứ tự ở lượt kế tiếp |
| **Độ tin cậy số học** | Dễ ảo giác khi ước lượng điểm | Công cụ toán học tách biệt (`calculate_repo_health_score`) |
| **Tính bền bỉ (Resilience)** | Phụ thuộc 100% kết nối LLM | Chế độ kép: `Gemini Function Calling` khi có API key và `Deterministic ReAct Fallback` khi ngoại tuyến |

### 2.2. Kiến trúc tổng thể và Luồng điều phối lai (Hybrid ReAct)
Trong `core/agentic_engine.py`, lớp `AgenticReActEngine` thực thi hai chế độ vận hành thống nhất trên cùng tập công cụ của `RepoIntelAgent` (`core/agent.py`):

* **Chế độ 1 — `Gemini Function Calling (Autonomous ReAct)`:** Khi người dùng cung cấp `GEMINI_API_KEY`, mô hình `gemini-3.5-flash-lite` nhận đặc tả JSON Schema của 6 công cụ và tự lập kế hoạch gọi hàm qua tối đa `8` lượt hội thoại đa bước. Nếu mô hình gọi một công cụ phụ thuộc trước khi có dữ liệu đầu vào (ví dụ gọi `extract_tech_signals` hoặc `audit_engineering_quality` trước bước trước đó), `_execute_tool_call` trả về trạng thái `error` kèm hướng dẫn để mô hình tự hiệu chỉnh ở lượt tiếp theo.
* **Chế độ 2 — `Deterministic ReAct Fallback`:** Khi không cấu hình API key (hoặc gặp lỗi mạng/hạn mức), hệ thống tự động vận hành chu trình 5 bước chuẩn xác và đảm bảo `_ensure_complete_context` hoàn tất toàn bộ đầu ra trước khi hiển thị giao diện.

```mermaid
flowchart TD
    User([Người dùng: URL GitHub + Mục tiêu + Optional API Keys]) --> Agent[RepoIntelAgent]
    Agent --> Engine{Có GEMINI_API_KEY?}

    Engine -- Có --> GeminiLoop[Gemini Function Calling Loop: tối đa 8 lượt]
    GeminiLoop -- Gọi sai thứ tự --> SelfCorrect[Trả Observation lỗi -> LLM tự sửa thứ tự]
    SelfCorrect --> GeminiLoop
    Engine -- Không / Fallback --> DetLoop[Deterministic ReAct Loop: 5 chu kỳ chuẩn]

    subgraph Tool_Registry [Tập 6 Công cụ Chuyên biệt]
        T1[1. fetch_github_repository]
        T2[2. audit_engineering_quality]
        T3[3. calculate_repo_health_score]
        T4[4. synthesize_audit_plan]
        T5[5. generate_dev_briefing]
        T6[6. extract_tech_signals]
    end

    GeminiLoop --> Tool_Registry
    DetLoop --> Tool_Registry
    Tool_Registry --> External[(GitHub Live REST API / Public Web & Atom Fallback)]
    Tool_Registry --> UI([Streamlit Dashboard 6 Tabs + AI Tech Lead Chat + Export])
```

---

## 3. Thiết kế chi tiết và Mô hình toán học

### 3.1. Cấu trúc thư mục dự án

```text
RepoIntelAgent/
├── .env.example                       # Biến môi trường tùy chọn (GEMINI_API_KEY, GEMINI_MODEL, GITHUB_TOKEN)
├── .gitignore                         # Loại trừ .venv, .env, __pycache__
├── .streamlit/config.toml             # Cấu hình Streamlit server & toolbar tối giản
├── app.py                             # Giao diện Streamlit Dashboard tối giản & 6 Tabs chức năng
├── config.py                          # Cấu hình trung tâm (DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite")
├── pyproject.toml                     # Metadata dự án & dependencies
├── requirements.txt                   # Danh sách thư viện Python
├── run.bat                            # Script khởi chạy nhanh trên Windows
├── test_agent.py                      # Bộ kiểm thử tự động 8 ca (Unit + Live API + Mocked Function Calling)
├── PROJECT_REPORT_VI.md               # Báo cáo tổng kết dạng Markdown
├── Bao_Cao_Du_An_RepoIntelAgent.docx  # Báo cáo Word (.docx) kèm ảnh chụp live test
├── core/
│   ├── models.py                      # 6 Pydantic v2 schemas (CommitItem, IssueItem, RepoData, ...)
│   ├── prompts.py                     # System prompts cho Repo Auditor & CTO synthesis
│   ├── agentic_engine.py              # Động cơ ReAct (Gemini Function Calling + Deterministic Fallback)
│   ├── agent.py                       # Lớp điều phối RepoIntelAgent & Tool Registry
│   └── chat_assistant.py              # Trợ lý hỏi đáp AI Tech Lead (Gemini + tóm tắt README offline)
├── tools/
│   ├── github_fetcher.py              # Thu thập dữ liệu GitHub (REST API + Cache 10p + Web/Atom Fallback)
│   ├── repo_auditor.py                # Kiểm toán cấu trúc kỹ thuật & 5 khía cạnh (/10)
│   ├── health_calculator.py           # Tính Health Score (0–100), Grade & Bus Factor Risk
│   ├── dev_briefing_generator.py      # Sinh hướng dẫn Quickstart, Checklist & phân bố ngôn ngữ (%)
│   └── report_exporter.py             # Xuất báo cáo .MD và .HTML (Print / PDF Ready)
├── screenshots/                       # Bộ 7 ảnh chụp màn hình Live Test thực tế
└── data/
    └── presets.json                   # 4 bộ snapshot mẫu dự phòng khi ngoại tuyến
```

### 3.2. Chuẩn hóa dữ liệu và Danh mục 6 công cụ
Toàn bộ dữ liệu trao đổi trong pipeline được kiểm tra kiểu tĩnh bằng **Pydantic v2** (`core/models.py`) gồm 6 lớp: `CommitItem`, `IssueItem`, `RepoData`, `EngineeringAuditResult`, `RepoHealthResult`, và `AuditActionPlan`.

| STT | Tên công cụ | Tệp cài đặt | Đầu vào chính | Đầu ra / Vai trò |
|---:|---|---|---|---|
| 1 | `fetch_github_repository` | `tools/github_fetcher.py` | URL GitHub hoặc `owner/repo` | `RepoData` (metadata, languages, root files, 15 commits, pure open issues, README) |
| 2 | `audit_engineering_quality` | `tools/repo_auditor.py` | `RepoData` | `EngineeringAuditResult` (6 cờ hạ tầng, 5 điểm khía cạnh `/10`, điểm mạnh, rủi ro) |
| 3 | `calculate_repo_health_score` | `tools/health_calculator.py` | `RepoData`, `EngineeringAuditResult` | `RepoHealthResult` (Health Score `0–100`, Grade `A+–D`, Bus Factor, Production verdict) |
| 4 | `synthesize_audit_plan` | `core/agent.py` | `RepoData`, `Audit`, `Health` | `AuditActionPlan` (tóm tắt điều hành, lộ trình `P0/P1/P2`, lưu ý pháp lý, onboarding) |
| 5 | `generate_dev_briefing` | `tools/dev_briefing_generator.py` | `RepoData`, `Audit`, `Health`, `Plan` | Hướng dẫn Quickstart & Checklist 5 bước tích hợp |
| 6 | `extract_tech_signals` | `tools/dev_briefing_generator.py` | `RepoData`, `EngineeringAuditResult` | Tỷ lệ ngôn ngữ (%) lọc nhiễu `<0.5%`, tệp cấu hình và checklist 6 tiêu chí |

### 3.3. Cơ chế thu thập dữ liệu bền bỉ (`tools/github_fetcher.py`)
Để đảm bảo độ ổn định trong điều kiện giới hạn `60 requests/giờ` của GitHub REST API khi chưa gắn `GITHUB_TOKEN`, hệ thống áp dụng chuỗi xử lý 4 lớp:
1. **In-memory TTL Cache:** Lưu kết quả theo khóa `(full_name, has_token)` trong `600` giây (`_CACHE_TTL_SECONDS = 600`).
2. **GitHub Live REST API:** Gọi các endpoint `/repos/{owner}/{repo}`, `/languages`, `/contents`, `/commits?per_page=15`, `/issues?state=open&per_page=30` (lọc bỏ Pull Requests để chỉ lấy Pure Open Issues) và `/readme`.
3. **Public Web + Atom Feed Fallback:** Nếu API trả về `403`/`429`, kiểm tra `presets.json`; nếu là repository bất kỳ chưa có trong preset, hệ thống tự động đọc trang GitHub công khai (`article.markdown-body` cho `README`, thư mục gốc từ `a.Link--primary`, suy luận ngôn ngữ từ tệp cấu hình) kết hợp feed XML chính thức `commits.atom` (lấy `15` commits mới nhất không tốn API quota).

### 3.4. Mô hình toán học chấm điểm (`tools/repo_auditor.py` & `tools/health_calculator.py`)
1. **Chấm điểm 5 khía cạnh kỹ thuật ($S_i \in [0, 10]$):**
   * $S_{\text{Docs}}$: Khởi tạo `3.0`, cộng `3.5` nếu có `README`, cộng `2.0` nếu độ dài $\ge 800$ ký tự, cộng `1.5` nếu có `homepage`.
   * $S_{\text{Activity}}$: Dựa theo số ngày kể từ lần push cuối ($d$): `9.5` ($d \le 7$), `8.2` ($d \le 30$), `6.5` ($d \le 90$), `4.5` ($d \le 180$), `2.5` ($d > 180$), và `1.5` nếu `Archived`.
   * $S_{\text{Testing\&CI}}$: `2.0` + `4.0` (có `tests`) + `3.0` (có `CI/CD`) + `1.0` (có `packaging`).
   * $S_{\text{Community}}$: Tổng hợp theo bậc *Stars* ($\ge 10\text{k}, \ge 1\text{k}, \ge 100$) và số tác giả đóng góp gần nhất ($u \ge 4$ hoặc $u \ge 2$).
   * $S_{\text{Governance}}$: `2.0` + `4.5` (có `LICENSE`) + `2.0` (chưa `Archived`) + `1.5` nếu tỷ lệ commit theo chuẩn *Conventional Commits* $\ge 40\%$.

2. **Điểm sức khỏe tổng hợp $H \in [0, 100]$:**
   $$H = 2.5 \cdot S_{\text{Activity}} + 2.5 \cdot S_{\text{Testing\&CI}} + 2.0 \cdot S_{\text{Docs}} + 1.5 \cdot S_{\text{Governance}} + 1.5 \cdot S_{\text{Community}}$$
   *(Nếu `is_archived == True`, áp dụng ngưỡng trần $H = \min(H, 38.0)$.)*

3. **Phân hạng, Bus Factor và Tỷ lệ Issues:**
   * **Xếp hạng (*Grade*):** $A^+$ ($H \ge 88$), $A$ ($H \ge 78$), $B$ ($H \ge 65$), $C$ ($H \ge 50$), $D$ ($H < 50$).
   * **Khuyến nghị tích hợp:** `Production Ready` khi $H \ge 75$, có `LICENSE` và chưa `Archived`; `Rủi ro cao` khi `Archived` hoặc $H < 50$; các trường hợp còn lại là `Cân nhắc kỹ`.
   * **Bus Factor Risk:** Dựa trên số tác giả riêng biệt $u$ trong $15$ commits gần nhất và tỷ trọng đóng góp lớn nhất $p_{\max}$: `Thấp` ($u \ge 4, p_{\max} < 60\%$), `Trung bình` ($u \ge 2, p_{\max} < 80\%$), `Cao` (còn lại).
   * **Tỷ lệ tồn đọng Issues:** $\text{IssueRate} = \frac{\text{open\_issues}}{\text{stars}} \times 1000$ khi $\text{stars} > 0$, và bằng `0.0` khi $\text{stars} = 0$ để tránh sai lệch chia cho `1`.

---

## 4. Thực nghiệm, Kiểm thử và Ảnh chụp Live Test

### 4.1. Kiểm thử tự động (`test_agent.py`)
Kiểm thử trên môi trường `.venv` (`Python 3.12.14`) sau lần chỉnh sửa cuối cùng: `py_compile` trên toàn bộ mã nguồn đạt mã thoát `0`, và bộ kiểm thử `test_agent.py` đạt **8/8 (100%)**:

| STT | Ca kiểm thử | Nội dung xác minh | Kết quả |
|---:|---|---|---|
| 1 | `URL Parser & Presets` | Tải `presets.json`, tách chuẩn URL GitHub và `owner/repo` | **Đạt** |
| 2 | `GitHub Live API` | Lấy dữ liệu `pallets/flask` (`74,779` stars khi live / `68,900` stars khi fallback) | **Đạt** |
| 3 | `Engineering Auditor` | Kiểm toán 5 khía cạnh, xác nhận `has_readme`, `has_license` | **Đạt** |
| 4 | `Health Score Calculator` | Tính điểm sức khỏe hợp lệ trong `[0, 100]` và hạng `A+–D` | **Đạt** |
| 5 | `ReAct 5-Cycle Pipeline` | Chạy đủ 5 chu kỳ, sinh `dev_briefing` và `tech_signals` | **Đạt** |
| 6 | `Report Exporter` | Xuất báo cáo Markdown (`> 400` ký tự) và HTML in ấn hợp lệ | **Đạt** |
| 7 | `AI Chat Assistant` | Kiểm tra cả câu hỏi Production lẫn câu hỏi `"dự án này là gì"` đọc từ `README` | **Đạt** |
| 8 | `Gemini Function Calling Loop` | Mock `google.genai.Client` cố tình gọi sai thứ tự để kiểm tra cơ chế tự sửa lỗi | **Đạt** |

### 4.2. Thực nghiệm Live Test đối chứng trên giao diện (`http://localhost:8501`)
Hệ thống được kiểm thử trực tiếp trên trình duyệt qua 2 tình huống đối lập thực tế:

| Tiêu chí quan sát | Case Study 1: `tiangolo/fastapi` *(Framework Production)* | Case Study 2: `shivaluma/Shop-nodejs-express-mongoose` *(Đồ án cũ ngừng bảo trì)* |
|---|---|---|
| **Nguồn dữ liệu** | `Offline Fallback (GitHub API Rate Limit)` | `GitHub Live REST API` |
| **Chế độ điều phối** | `Deterministic ReAct Fallback` (`5` bước) | `Gemini Function Calling (Autonomous ReAct)` (`7` bước, `gemini-3.5-flash-lite`) |
| **Stars / Forks / Issues** | `81,500` Stars / `6,900` Forks / `320` Issues (`3.9` / 1k stars) | `24` Stars / `26` Forks / `13` Issues (`541.7` / 1k stars) |
| **Bảo trì gần nhất** | `0` ngày trước (`Active`) | `1,405` ngày trước (`Stale`) |
| **Hạ tầng kỹ thuật** | `README`, `LICENSE (MIT)`, `Tests`, `CI/CD`, `Packaging` (`5/6`) | Chỉ có `README`, `Packaging` (`2/6`); thiếu `LICENSE`, `Tests`, `CI/CD`, `Docker` |
| **Health Score & Kết luận** | **`93.0/100 (Hạng A+)` — `Production Ready`** | **`46.0/100 (Hạng D)` — `Rủi ro cao (Không khuyến nghị Production)`** |

**Quan sát nổi bật trong quá trình Live Test & Các lỗi đã khắc phục:**
1. **Hành vi tự sửa lỗi thực tế của Gemini Function Calling:** Trong phiên chạy thực tế với `shivaluma/Shop-nodejs-express-mongoose`, ở Chu kỳ 2 mô hình `gemini-3.5-flash-lite` đã gọi trước `extract_tech_signals` khi chưa chạy `audit_engineering_quality`; công cụ điều phối trả về `{"status": "error", "message": "Cần gọi audit_engineering_quality trước."}` và mô hình đã tự động gọi lại `audit_engineering_quality` ở Chu kỳ 3 để hoàn tất chuỗi phân tích (Hình 4.6).
2. **Xử lý tương thích model Gemini mới:** Phát hiện `gemini-2.5-flash` trả về lỗi `404 NOT_FOUND` đối với API key mới; đã cập nhật model mặc định sang `gemini-3.5-flash-lite`.
3. **Xử lý trường hợp biên dữ liệu:** Khắc phục lỗi chia cho `max(1, stars)` gây ra hiển thị `2000.0 issues / 1.000 stars` khi `stars == 0`; loại bỏ chuỗi lặp ` - GitHub - owner/repo:` trong `<meta name="description">`.

### 4.3. Ảnh chụp màn hình Live Test giao diện thực tế

**Hình 4.1:** Giao diện khởi đầu tối giản, khoa học với thanh nhập URL GitHub trực tiếp và popover `Cài đặt API`.  
![Giao diện chờ RepoIntel](screenshots/01_waiting_screen.png)

**Hình 4.2:** Kết quả thẩm định `tiangolo/fastapi` (`93.0/100 — Hạng A+`), 4 thẻ chỉ số định lượng và Nhật ký ReAct 5 bước.  
![Kết quả thẩm định fastapi](screenshots/02_verdict_and_react.png)

**Hình 4.3:** Tab `Chỉ số & Ngôn ngữ` với 6 tiêu chí kiểm toán hạ tầng, biểu đồ Radar 5 khía cạnh và biểu đồ phân bố ngôn ngữ (`Python 99.2%`, `Shell 0.8%`).  
![Chỉ số kỹ thuật và biểu đồ Plotly](screenshots/03_metrics_and_charts.png)

**Hình 4.4:** Tab `Hỏi đáp` (chế độ đọc trực tiếp `README`) với câu hỏi `"Dự án này là gì?"` cho `tiangolo/fastapi`.  
![Hỏi đáp theo README](screenshots/04_qa_assistant.png)

**Hình 4.5:** Kết quả Live Test đối chứng trên `shivaluma/Shop-nodejs-express-mongoose` bằng `GitHub Live REST API` (`46.0/100 — Hạng D`, `24 Stars`, `13 Open Issues`, `1405 ngày trước`).  
![Kết quả thẩm định shivaluma](screenshots/05_shivaluma_audit.png)

**Hình 4.6:** Nhật ký `Gemini Function Calling (Autonomous ReAct)` ghi nhận hành vi tự sửa thứ tự gọi công cụ của `gemini-3.5-flash-lite` (Chu kỳ 2 → Chu kỳ 3).  
![Nhật ký Gemini Function Calling tự sửa lỗi](screenshots/06_gemini_react_self_correction.png)

**Hình 4.7:** Tab `Hỏi đáp` chạy thật với `gemini-3.5-flash-lite` phân tích chi tiết các tính năng và rủi ro kỹ thuật của `Shop-nodejs-express-mongoose`.  
![Hỏi đáp thực tế với Gemini 3.5 Flash Lite](screenshots/07_gemini_qa_real.png)

---

## 5. Đánh giá hạn chế, Kết luận và Hướng phát triển

### 5.1. Hạn chế hiện tại
* Khi chưa cung cấp `GITHUB_TOKEN`, GitHub REST API giới hạn `60 requests/giờ` theo địa chỉ IP; khi rơi về chế độ dự phòng web công khai, chỉ số *Stars* và chi tiết tỷ lệ byte ngôn ngữ không hiển thị được đầy đủ như REST API.
* Việc phát hiện `Tests` và `CI/CD` hiện dựa trên quy ước đặt tên tệp/thư mục ở cấp thư mục gốc repository, chưa phân tích sâu độ phủ mã nguồn (*code coverage*) bên trong từng thư mục con.

### 5.2. Kết luận và Hướng phát triển
Dự án **RepoIntelAgent** đã hoàn thành đầy đủ mục tiêu của Nhiệm vụ 15: xây dựng thành công một hệ thống **Agentic AI** có vòng lặp ReAct thực thụ (hỗ trợ cả **Gemini Function Calling** tự chọn công cụ & tự sửa lỗi lẫn chế độ fallback xác định), tích hợp nguồn dữ liệu thật từ GitHub, chấm điểm toán học minh bạch và giao diện web khoa học.

Trong giai đoạn tiếp theo, hệ thống có thể mở rộng theo ba hướng:
1. Tích hợp cơ sở dữ liệu lỗ hổng bảo mật **OSV / GitHub Advisory API** để kiểm tra CVE của các gói phụ thuộc (`requirements.txt`, `package.json`).
2. Hỗ trợ **so sánh song song 2–3 repository** trên cùng một biểu đồ Radar để hỗ trợ ra quyết định chọn thư viện thay thế.
3. Phân tích biểu đồ tần suất commit theo chuỗi thời gian `52 tuần` nhằm phát hiện xu hướng suy giảm bảo trì sớm hơn.

---

## 6. Hướng dẫn cài đặt và Tài liệu tham khảo

### 6.1. Cài đặt và Khởi chạy nhanh
```powershell
# 1. Tạo môi trường ảo & cài đặt thư viện (Python 3.10+)
uv venv
.venv\Scripts\activate
uv pip install -r requirements.txt

# 2. (Tùy chọn) Tạo .env để lưu sẵn GEMINI_API_KEY hoặc GITHUB_TOKEN
copy .env.example .env

# 3. Chạy bộ kiểm thử tự động (8/8 tests)
.venv\Scripts\python test_agent.py

# 4. Khởi chạy giao diện Streamlit tại http://localhost:8501
.venv\Scripts\streamlit run app.py
```
*(Trên Windows có thể chạy nhanh bằng file [run.bat](run.bat).)*

### 6.2. Tài liệu tham khảo
1. Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., & Cao, Y. (2022). *ReAct: Synergizing Reasoning and Acting in Language Models*. arXiv:2210.03629.
2. Google AI for Developers. *Google GenAI Python SDK & Function Calling Documentation*. https://ai.google.dev/
3. GitHub Docs. *GitHub REST API Documentation — Repositories, Commits, Issues & Contents*. https://docs.github.com/en/rest
4. Pydantic Documentation. *Data validation using Python type hints (Pydantic v2)*. https://docs.pydantic.dev/
