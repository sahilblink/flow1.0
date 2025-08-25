
#!/usr/bin/env python3

"""
Startup verification script to check if the application can run properly
"""

import os
import sys
import importlib.util

def check_python_version():
    """Check Python version"""
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        print(f"✅ Python version: {sys.version}")
        return True
    else:
        print(f"❌ Python version too old: {sys.version}")
        return False

def check_required_packages():
    """Check if required packages are installed"""
    required_packages = [
        'flask', 'flask_cors', 'flask_sqlalchemy', 
        'requests', 'sqlalchemy', 'werkzeug'
    ]
    
    missing_packages = []
    for package in required_packages:
        spec = importlib.util.find_spec(package)
        if spec is None:
            missing_packages.append(package)
        else:
            print(f"✅ {package} is installed")
    
    if missing_packages:
        print(f"❌ Missing packages: {missing_packages}")
        return False
    return True

def check_environment_variables():
    """Check critical environment variables"""
    required_vars = ['DATABASE_URL']
    optional_vars = ['META_ACCESS_TOKEN', 'OPENROUTER_API_KEY', 'SESSION_SECRET']
    
    all_good = True
    
    for var in required_vars:
        if os.environ.get(var):
            print(f"✅ {var} is set")
        else:
            print(f"❌ {var} is missing (required)")
            all_good = False
    
    for var in optional_vars:
        if os.environ.get(var):
            print(f"✅ {var} is set")
        else:
            print(f"⚠️ {var} is missing (optional)")
    
    return all_good

def check_file_structure():
    """Check if required files exist"""
    required_files = [
        'app.py', 'models.py', 'requirements.txt', 
        'templates/dashboard.html', 'templates/flow_builder.html'
    ]
    
    missing_files = []
    for file_path in required_files:
        if os.path.exists(file_path):
            print(f"✅ {file_path} exists")
        else:
            missing_files.append(file_path)
            print(f"❌ {file_path} missing")
    
    return len(missing_files) == 0

def test_app_import():
    """Test if app.py can be imported without errors"""
    try:
        import app
        print("✅ app.py imports successfully")
        return True
    except Exception as e:
        print(f"❌ Error importing app.py: {str(e)}")
        return False

def main():
    """Run all verification checks"""
    print("🔍 Starting application verification...\n")
    
    checks = [
        ("Python Version", check_python_version),
        ("Required Packages", check_required_packages),
        ("Environment Variables", check_environment_variables),
        ("File Structure", check_file_structure),
        ("App Import Test", test_app_import)
    ]
    
    passed = 0
    total = len(checks)
    
    for check_name, check_func in checks:
        print(f"\n--- {check_name} ---")
        if check_func():
            passed += 1
    
    print(f"\n{'='*50}")
    print(f"VERIFICATION RESULTS: {passed}/{total} checks passed")
    
    if passed == total:
        print("🎉 All checks passed! Application should run successfully.")
        print("\nTo start the application, run:")
        print("python3 app.py")
    else:
        print("⚠️  Some checks failed. Please fix the issues above before running.")
    
    return passed == total

if __name__ == "__main__":
    main()
