@echo off
REM Youth Digital Readiness Index - Windows Environment Setup

echo 🌍 Youth Digital Readiness Index - Environment Setup
echo ===================================================

REM Check Python version
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python not found. Please install Python 3.10+ first.
    pause
    exit /b 1
)

REM Create virtual environment
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo 📚 Upgrading pip...
python -m pip install --upgrade pip

REM Install dependencies
echo 📚 Installing dependencies...
pip install -r requirements.txt

REM Create directories
echo 📁 Creating directories...
if not exist "data\raw" mkdir data\raw
if not exist "data\processed" mkdir data\processed
if not exist "data\sample" mkdir data\sample

REM Setup environment file
if not exist ".env" (
    echo ⚙️ Setting up environment file...
    copy .env.example .env
    echo ✏️ Please edit .env file with your configuration
)

REM Setup database (optional)
echo 🐘 Database setup (optional)...
echo To start PostgreSQL with Docker:
echo   docker-compose up -d postgres
echo.
echo To create tables manually:
echo   python etl\load.py

echo.
echo ✅ Environment setup complete!
echo.
echo 🚀 Next steps:
echo   1. Edit .env file if needed
echo   2. Run: scripts\sample_run.bat
echo   3. Or run individual components:
echo      - python etl\ingest.py
echo      - python etl\transform.py
echo      - python models\index_builder.py
echo      - streamlit run app\app.py

pause