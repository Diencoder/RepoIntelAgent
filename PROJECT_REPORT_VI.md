# BÁO CÁO TỔNG KẾT DỰ ÁN MÔN HỌC
## ĐỀ TÀI: XÂY DỰNG HỆ THỐNG AGENTIC AI TỰ CHỦ THẨM ĐỊNH CHẤT LƯỢNG & RỦI RO MÃ NGUỒN GITHUB REPOSITORY

**Tên dự án:** RepoIntelAgent — *GitHub Repository Auditor & Tech Due-Diligence Agent* (v1.0.0)  
**Nhiệm vụ 15:** Triển khai 1 dự án thực tế liên quan đến Agentic AI  

---

* **Sinh viên thực hiện:** [Họ và tên sinh viên]
* **Mã số sinh viên:** [MSSV]
* **Lớp / Khóa:** [Tên lớp]
* **Giảng viên hướng dẫn:** [Tên giảng viên]
* **Công nghệ cốt lõi:** Python 3.12, Agentic AI (5-Cycle ReAct + Tool Calling), GitHub REST API, Google Gemini API (`gemini-3.5-flash-lite`), Pydantic v2, Streamlit, Plotly

---

## CHƯƠNG 1: ĐẶT VẤN ĐỀ VÀ MỤC TIÊU DỰ ÁN

### 1.1. Bối cảnh thực tế
Khi lựa chọn các thư viện, framework hoặc dự án mã nguồn mở trên GitHub để tích hợp vào sản phẩm hoặc đồ án:
1. **Đánh giá cảm tính theo số Stars:** Nhiều repository có lượng Stars lớn nhưng thực tế đã ngừng cập nhật nhiều tháng, tồn đọng hàng nghìn lỗi chưa xử lý, thiếu bộ kiểm thử tự động hoặc không có giấy phép sử dụng rõ ràng.
2. **Tốn thời gian thẩm định thủ công:** Việc đọc từng mục (cây thư mục, CI/CD, danh sách commit gần nhất, tác giả đóng góp chính, issues, README) lặp đi lặp lại rất tốn công sức.
3. **Nhu cầu dữ liệu thật ổn định:** GitHub REST API cho phép truy xuất dữ liệu thật theo thời gian thực cho mọi repository công khai mà không gặp rào cản CAPTCHA hay tường lửa chặn bot.

### 1.2. Mục tiêu của RepoIntelAgent
Xây dựng hệ thống **RepoIntelAgent** đóng vai trò một **Chuyên gia Thẩm định Kỹ thuật Ảo (Virtual Tech Due-Diligence Auditor)**:
* Tự động kết nối **GitHub REST API** thu thập dữ liệu thật từ bất kỳ URL GitHub hoặc chuỗi `owner/repo` nào.
* Tự động kiểm toán 6 yếu tố hạ tầng kỹ thuật (`README`, `LICENSE`, `Tests`, `CI/CD`, `Packaging`, `Docker`), tần suất commit và rủi ro tập trung tác giả (`Bus Factor`).
* Tách biệt phép tính điểm số sang công cụ Python xác định (`tools/health_calculator.py`) để tính **Health Score (0–100)** và xếp hạng `A+` đến `D`.
* Đưa ra kết luận tích hợp (`Production Ready`, `Cân nhắc kỹ`, `Rủi ro cao`), lộ trình cải tiến `P0/P1/P2`, hướng dẫn onboarding, trợ lý chat AI Tech Lead và xuất báo cáo `.HTML` / `.CSV` / `.MD`.

---

## CHƯƠNG 2: KIẾN TRÚC AGENTIC AI & VÒNG LẶP REACT

### 2.1. So sánh Chatbot thông thường vs. Agentic AI

| Tiêu chí | LLM Chatbot truyền thống | Hệ thống Agentic AI (`RepoIntelAgent`) |
|---|---|---|
| **Truy xuất dữ liệu** | Chỉ đọc văn bản tĩnh được dán vào | Tự động gọi GitHub REST API lấy dữ liệu thật thời gian thực |
| **Cơ chế suy luận** | 1 lượt Prompt – Response | Vòng lặp ReAct (`Gemini Function Calling` tự chọn Tool khi có API key; Fallback 5 bước khi offline) |
| **Tính toán điểm số** | Dễ ước lượng cảm tính | Công cụ toán học xác định (`calculate_repo_health_score`) |
| **Phản tư & cảnh báo** | Không có | Tự cảnh báo rủi ro khi Health Score < 65 hoặc repo ở trạng thái Archived |

### 2.2. Quy trình 5 chu kỳ ReAct & 6 công cụ
`RepoIntelAgent` (`core/agent.py`) điều phối `AgenticReActEngine` (`core/agentic_engine.py`) qua 5 chu kỳ:
1. **Chu kỳ 1 — Repo Scout (`fetch_github_repository`):** Gọi GitHub REST API lấy metadata, ngôn ngữ, cây thư mục gốc, 15 commits gần nhất, open issues và README.
2. **Chu kỳ 2 — Engineering Auditor (`audit_engineering_quality`):** Kiểm toán CI/CD, Tests, License, Docker, Packaging, số ngày từ lần push cuối và tỷ lệ đóng góp tác giả; chấm điểm 5 khía cạnh (`/10`).
3. **Chu kỳ 3 — Health Calculator (`calculate_repo_health_score`):** Tính điểm trọng số (0–100), xếp hạng (`A+` đến `D`), Bus Factor Risk và mức độ sẵn sàng Production.
4. **Chu kỳ 4 — Tech Strategist (`synthesize_audit_plan`):** Tổng hợp điểm mạnh, rủi ro, đề xuất cải tiến `P0/P1/P2` và lưu ý pháp lý.
5. **Chu kỳ 5 — Developer Briefing (`generate_dev_briefing` & `extract_tech_signals`):** Tạo hướng dẫn Quickstart, checklist tích hợp và phân bố ngôn ngữ lập trình.

---

## CHƯƠNG 3: THIẾT KẾ HỆ THỐNG, MÔ HÌNH DỮ LIỆU & TOÁN HỌC

### 3.1. Mô hình dữ liệu chuẩn hóa (`core/models.py`)
Hệ thống định nghĩa 6 schema Pydantic v2: `CommitItem`, `IssueItem`, `RepoData`, `EngineeringAuditResult`, `RepoHealthResult` và `AuditActionPlan`.

### 3.2. Công thức tính Health Score (`tools/health_calculator.py`)
$$\text{Health Score} = 2.5 \cdot S_{\text{Activity}} + 2.5 \cdot S_{\text{Testing\&CI}} + 2.0 \cdot S_{\text{Docs}} + 1.5 \cdot S_{\text{Governance}} + 1.5 \cdot S_{\text{Community}}$$

Phân hạng kết quả:
* `>= 88`: **A+** | `>= 78`: **A** | `>= 65`: **B** | `>= 50`: **C** | `< 50`: **D**
* Repo bị `Archived` bị giới hạn tối đa `38.0` điểm và gắn nhãn **Rủi ro cao (Không khuyến nghị Production)**.

### 3.3. Giao diện Dashboard (`app.py`)
* **Sidebar:** Chọn mục tiêu phân tích và cấu hình API tùy chọn (`GitHub Token`, `Gemini API Key`). Toàn bộ luồng nhập liệu được đặt trực tiếp tại thanh nhập URL trên màn hình chính.
* **Màn hình kết quả:** 4 thẻ chỉ số định lượng và **6 Tabs**:
  1. `Tổng quan & Đánh giá` (kèm `Nhật ký suy luận Agent` 5 chu kỳ ReAct)
  2. `Chỉ số & Ngôn ngữ` (6 tiêu chí kỹ thuật, Radar 5 trục & biểu đồ ngôn ngữ Plotly)
  3. `Commits & Issues`
  4. `README & Tích hợp`
  5. `Hỏi đáp`
  6. `Xuất báo cáo` (`.HTML`, `.CSV`, `.MD`)

---

## CHƯƠNG 4: KẾT QUẢ KIỂM THỬ & LIVE TEST THỰC TẾ

### 4.1. Kiểm thử tự động (`test_agent.py`) & Compile Check
* Kiểm tra cú pháp `py_compile` cho toàn bộ file Python (`app.py`, `config.py`, `test_agent.py`, `core/*.py`, `tools/*.py`): **Pass (exit code 0)**.
* Chạy `.venv\Scripts\python.exe test_agent.py`: **8/8 ca kiểm thử đạt 100%**, bao gồm cả ca kiểm thử **Gemini Function Calling & tự sửa lỗi thứ tự gọi tool** (với mocked `google.genai.Client`).

### 4.2. Thực nghiệm Live Test đối chứng trên `http://localhost:8501`

| Tiêu chí | Case Study 1: `tiangolo/fastapi` | Case Study 2: `shivaluma/Shop-nodejs-express-mongoose` |
|---|---|---|
| **Nguồn dữ liệu** | `Offline Fallback (GitHub API Rate Limit)` | `GitHub Live REST API` |
| **Chế độ điều phối** | `Deterministic ReAct Fallback` (`5` bước) | `Gemini Function Calling (Autonomous ReAct)` (`7` bước, `gemini-3.5-flash-lite`) |
| **Stars / Forks / Issues** | `81,500` / `6,900` / `320` (`3.9`/1k stars) | `24` / `26` / `13` (`541.7`/1k stars) |
| **Bảo trì gần nhất** | `0` ngày (`Active`) | `1,405` ngày (`Stale`) |
| **Health Score & Kết luận** | **`93.0/100 (A+)` — `Production Ready`** | **`46.0/100 (D)` — `Rủi ro cao (Không khuyến nghị Production)`** |

*Trong phiên chạy `shivaluma/Shop-nodejs-express-mongoose`, ở Chu kỳ 2 mô hình `gemini-3.5-flash-lite` đã gọi trước `extract_tech_signals`, nhận thông báo lỗi thiếu điều kiện tiên quyết từ công cụ và tự động sửa thứ tự gọi lại `audit_engineering_quality` ở Chu kỳ 3.*

### 4.3. Ảnh chụp màn hình Live Test giao diện thực tế

**Hình 4.1:** Giao diện tối giản & thanh nhập URL GitHub trực tiếp.  
![Màn hình chính RepoIntel](screenshots/01_waiting_screen.png)

**Hình 4.2:** Kết quả thẩm định `tiangolo/fastapi` (`93.0/100 — A+`), 4 thẻ chỉ số & Nhật ký ReAct 5 bước.  
![Tổng quan và nhật ký ReAct](screenshots/02_verdict_and_react.png)

**Hình 4.3:** Tab Chỉ số & Ngôn ngữ (6 tiêu chí hạ tầng, Radar 5 khía cạnh & biểu đồ ngôn ngữ Plotly).  
![Chỉ số kỹ thuật và biểu đồ](screenshots/03_metrics_and_charts.png)

**Hình 4.4:** Tab Hỏi đáp (tóm tắt trực tiếp từ README).  
![Hỏi đáp theo README](screenshots/04_qa_assistant.png)

**Hình 4.5:** Live Test đối chứng `shivaluma/Shop-nodejs-express-mongoose` bằng `GitHub Live REST API` (`46.0/100 — D`).  
![Kết quả thẩm định shivaluma](screenshots/05_shivaluma_audit.png)

**Hình 4.6:** Nhật ký `Gemini Function Calling` ghi nhận hành vi tự sửa thứ tự gọi tool (Chu kỳ 2 → Chu kỳ 3).  
![Nhật ký Gemini Function Calling tự sửa lỗi](screenshots/06_gemini_react_self_correction.png)

**Hình 4.7:** Tab Hỏi đáp chạy thật với `gemini-3.5-flash-lite`.  
![Hỏi đáp thực tế với Gemini 3.5 Flash Lite](screenshots/07_gemini_qa_real.png)

---

## CHƯƠNG 5: HƯỚNG DẪN CÀI ĐẶT, KẾT LUẬN & HƯỚNG PHÁT TRIỂN

### 5.1. Hướng dẫn cài đặt và chạy
```powershell
uv venv
.venv\Scripts\activate
uv pip install -r requirements.txt
.venv\Scripts\python test_agent.py
.venv\Scripts\streamlit run app.py
```

### 5.2. Kết luận & Hướng phát triển
Dự án **RepoIntelAgent** đáp ứng đầy đủ yêu cầu của Nhiệm vụ 15 về Agentic AI với nguồn dữ liệu thật ổn định 100% từ GitHub REST API, vòng lặp ReAct 5 chu kỳ, kiểm toán định lượng tách biệt và giao diện Dashboard trực quan. Trong tương lai có thể mở rộng thêm quét lỗ hổng bảo mật (`OSV / Dependabot API`), so sánh trực tiếp 2–3 repository cùng lúc và phân tích biểu đồ lịch sử commit 52 tuần.
