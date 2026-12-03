@echo off
chcp 65001 >nul
title Tim sach tu anh bia
cd /d "%~dp0"

if not exist "venv\Scripts\activate.bat" (
    echo Khong tim thay moi truong venv trong thu muc nay.
    echo Hay tao venv va cai thu vien truoc, xem file QUA_TRINH_LAM_VIEC.md
    pause
    exit /b 1
)

call "venv\Scripts\activate.bat"
echo Dang mo ung dung, trinh duyet se tu bat len...
echo (Dong cua so nay de tat ung dung)
python -m streamlit run app.py
pause
