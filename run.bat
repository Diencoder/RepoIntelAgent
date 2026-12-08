@echo off
chcp 65001 > nul
echo ====================================================================
echo  Khoi dong RepoIntelAgent - GitHub Repository Auditor AI Agent
echo ====================================================================
echo.

IF NOT EXIST ".venv" (
    echo [1/2] Dang tao moi truong ao .venv...
    uv venv
    call .venv\Scripts\activate
    echo [2/2] Dang cai dat cac thu vien can thiet...
    uv pip install -r requirements.txt
) ELSE (
    call .venv\Scripts\activate
)

echo.
echo Dang khoi chay giao dien Streamlit Dashboard...
echo Truy cap http://localhost:8501 tren trinh duyet!
echo.
.venv\Scripts\streamlit run app.py
pause
