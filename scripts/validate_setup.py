"""
Setup Validation Script - Youth Digital Readiness Index
Validates that all components are properly configured
"""

import os
import sys
import importlib
from pathlib import Path
import pandas as pd

def check_python_version():
    """Check Python version"""
    version = sys.version_info
    if version.major == 3 and version.minor >= 10:
        print("✅ Python version:", f"{version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print("❌ Python 3.10+ required, found:", f"{version.major}.{version.minor}.{version.micro}")
        return False

def check_dependencies():
    """Check required dependencies"""
    required_packages = [
        'pandas', 'numpy', 'requests', 'sqlalchemy', 
        'scikit-learn', 'plotly', 'streamlit', 'pycountry'
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            importlib.import_module(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - not installed")
            missing_packages.append(package)
    
    return len(missing_packages) == 0

def check_directory_structure():
    """Check project directory structure"""
    required_dirs = [
        'data/raw', 'data/processed', 'data/sample',
        'etl', 'db', 'models', 'app', 'tests', 'scripts', 'docs'
    ]
    
    missing_dirs = []
    for dir_path in required_dirs:
        if Path(dir_path).exists():
            print(f"✅ {dir_path}/")
        else:
            print(f"❌ {dir_path}/ - missing")
            missing_dirs.append(dir_path)
    
    return len(missing_dirs) == 0

def check_key_files():
    """Check key project files"""
    required_files = [
        'requirements.txt',
        'etl/ingest.py',
        'etl/transform.py', 
        'etl/load.py',
        'models/index_builder.py',
        'app/app.py',
        'db/schema.sql',
        'scripts/sample_run.sh'
    ]
    
    missing_files = []
    for file_path in required_files:
        if Path(file_path).exists():
            print(f"✅ {file_path}")
        else:
            print(f"❌ {file_path} - missing")
            missing_files.append(file_path)
    
    return len(missing_files) == 0

def test_etl_imports():
    """Test ETL module imports"""
    try:
        sys.path.append('.')
        from etl.ingest import DataIngester
        from etl.transform import DataTransformer
        from etl.load import DatabaseLoader
        from models.index_builder import ReadinessIndexBuilder
        
        print("✅ All ETL modules import successfully")
        return True
    except Exception as e:
        print(f"❌ ETL import error: {e}")
        return False

def test_sample_data_creation():
    """Test sample data creation"""
    try:
        from etl.ingest import DataIngester
        
        ingester = DataIngester("data")
        df = ingester.load_ilo_data()  # Creates sample data
        
        if len(df) > 0:
            print(f"✅ Sample data creation works ({len(df)} records)")
            return True
        else:
            print("❌ Sample data creation failed - no records")
            return False
    except Exception as e:
        print(f"❌ Sample data creation error: {e}")
        return False

def check_environment_file():
    """Check environment configuration"""
    if Path('.env').exists():
        print("✅ .env file exists")
        return True
    elif Path('.env.example').exists():
        print("⚠️ .env.example exists but .env missing - copy and configure")
        return True
    else:
        print("❌ No environment configuration files found")
        return False

def main():
    """Run all validation checks"""
    print("🌍 Youth Digital Readiness Index - Setup Validation")
    print("=" * 55)
    
    checks = [
        ("Python Version", check_python_version),
        ("Dependencies", check_dependencies),
        ("Directory Structure", check_directory_structure),
        ("Key Files", check_key_files),
        ("ETL Imports", test_etl_imports),
        ("Sample Data", test_sample_data_creation),
        ("Environment Config", check_environment_file)
    ]
    
    results = []
    for check_name, check_func in checks:
        print(f"\n📋 {check_name}:")
        print("-" * 30)
        result = check_func()
        results.append((check_name, result))
    
    # Summary
    print("\n" + "=" * 55)
    print("📊 VALIDATION SUMMARY")
    print("=" * 55)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for check_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{check_name:.<30} {status}")
    
    print(f"\nOverall: {passed}/{total} checks passed")
    
    if passed == total:
        print("\n🎉 All checks passed! Your setup is ready.")
        print("\n🚀 Next steps:")
        print("   1. Run: python scripts/validate_setup.py")
        print("   2. Run: bash scripts/sample_run.sh")
        print("   3. Open: http://localhost:8501")
    else:
        print(f"\n⚠️ {total - passed} checks failed. Please fix the issues above.")
        print("\n💡 Common fixes:")
        print("   - Install missing packages: pip install -r requirements.txt")
        print("   - Create missing directories: mkdir -p data/raw data/processed")
        print("   - Copy environment file: cp .env.example .env")

if __name__ == "__main__":
    main()