"""
Setup Verification Script for YouTube RAG Assistant

Checks all prerequisites before running the bot:
- Python version
- Required packages
- API keys
- Pinecone index
- OpenAI connection
"""

import os
import sys
from typing import Tuple

# Fix Windows UTF-8 encoding
if os.name == 'nt':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')


def check_python_version() -> Tuple[bool, str]:
    """Check Python version >= 3.9"""
    version = sys.version_info
    if version >= (3, 9):
        return True, f"✅ Python {version.major}.{version.minor}.{version.micro}"
    return False, f"❌ Python {version.major}.{version.minor} (need 3.9+)"


def check_packages() -> Tuple[bool, str]:
    """Check required packages are installed"""
    required = {
        "aiogram": "3.3.0",
        "langchain": "1.2.10",
        "langchain_openai": "1.1.9",
        "langchain_pinecone": "0.2.13",
        "pinecone": "6.0.0",
        "youtube_transcript_api": "1.2.4",
        "dotenv": "1.0.0",
        "pydantic": "2.0.0",
    }
    
    missing = []
    installed = {}
    
    for package, min_version in required.items():
        try:
            if package == "dotenv":
                import importlib
                mod = importlib.import_module("dotenv")
            else:
                mod = __import__(package)
            
            version = getattr(mod, "__version__", "unknown")
            installed[package] = version
        except ImportError:
            missing.append(package)
    
    if missing:
        return False, f"❌ Missing packages: {', '.join(missing)}"
    
    return True, f"✅ All packages installed"


def check_env_file() -> Tuple[bool, str]:
    """Check .env file exists"""
    if os.path.exists(".env"):
        return True, "✅ .env file found"
    return False, "❌ .env file not found (copy .env.example to .env)"


def check_api_keys() -> Tuple[bool, str]:
    """Check API keys are configured"""
    from dotenv import load_dotenv
    load_dotenv()
    
    keys = {
        "TELEGRAM_BOT_TOKEN": os.getenv("TELEGRAM_BOT_TOKEN"),
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY"),
        "PINECONE_API_KEY": os.getenv("PINECONE_API_KEY"),
        "PINECONE_INDEX_NAME": os.getenv("PINECONE_INDEX_NAME"),
    }
    
    missing = []
    invalid = []
    
    for key, value in keys.items():
        if not value:
            missing.append(key)
        elif value.startswith("your_"):
            invalid.append(key)
    
    if missing:
        return False, f"❌ Missing keys: {', '.join(missing)}"
    if invalid:
        return False, f"❌ Invalid keys (still placeholder): {', '.join(invalid)}"
    
    return True, "✅ All API keys configured"


def check_pinecone_connection() -> Tuple[bool, str]:
    """Check Pinecone connection and index"""
    try:
        from dotenv import load_dotenv
        from pinecone import Pinecone
        
        load_dotenv()
        
        api_key = os.getenv("PINECONE_API_KEY")
        index_name = os.getenv("PINECONE_INDEX_NAME")
        
        if not api_key or not index_name:
            return False, "❌ Pinecone credentials missing"
        
        pc = Pinecone(api_key=api_key)
        index = pc.Index(index_name)
        stats = index.describe_index_stats()
        
        return True, f"✅ Pinecone connected: {index_name}"
    except Exception as e:
        return False, f"❌ Pinecone error: {str(e)}"


def check_openai_connection() -> Tuple[bool, str]:
    """Check OpenAI API connection"""
    try:
        from dotenv import load_dotenv
        from openai import OpenAI
        
        load_dotenv()
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return False, "❌ OpenAI API key missing"
        
        client = OpenAI(api_key=api_key)
        
        # Test with a simple request
        models = client.models.list()
        
        return True, "✅ OpenAI connected"
    except Exception as e:
        error_msg = str(e)
        if "authentication" in error_msg.lower():
            return False, "❌ OpenAI authentication failed (invalid API key)"
        elif "insufficient_quota" in error_msg.lower():
            return False, "❌ OpenAI quota exceeded (add credits)"
        return False, f"❌ OpenAI error: {error_msg[:100]}"


def main():
    """Run all checks"""
    print("=" * 80)
    print("YouTube RAG Assistant - Setup Verification")
    print("=" * 80)
    print()
    
    checks = [
        ("Python Version", check_python_version),
        ("Required Packages", check_packages),
        (".env File", check_env_file),
        ("API Keys", check_api_keys),
        ("Pinecone Connection", check_pinecone_connection),
        ("OpenAI Connection", check_openai_connection),
    ]
    
    results = []
    
    for name, check_func in checks:
        print(f"Checking {name}...")
        try:
            success, message = check_func()
            results.append((name, success, message))
            print(f"  {message}")
        except Exception as e:
            results.append((name, False, f"❌ Error: {str(e)}"))
            print(f"  ❌ Error: {str(e)}")
        print()
    
    # Summary
    print("=" * 80)
    print("Summary")
    print("=" * 80)
    
    passed = sum(1 for _, success, _ in results if success)
    total = len(results)
    
    for name, success, message in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status:8} {name}")
    
    print()
    print(f"Checks passed: {passed}/{total}")
    print()
    
    if passed == total:
        print("🎉 All checks passed! You're ready to run the bot:")
        print()
        print("   python main_optimized.py")
        print()
        return 0
    else:
        print("⚠️  Some checks failed. Please fix the issues above.")
        print()
        print("Common fixes:")
        print("  - Install packages: pip install -r requirements.txt")
        print("  - Create .env file: cp .env.example .env")
        print("  - Add your API keys to .env")
        print("  - Create Pinecone index at app.pinecone.io")
        print("  - Add credits to OpenAI account")
        print()
        return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
