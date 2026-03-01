"""
Complete Demo Runner

This script will:
1. Check if the server is running
2. If not, provide instructions to start it
3. Run example API calls
"""

import subprocess
import sys
import time
import httpx
from pathlib import Path


def is_server_running(url="http://localhost:8000"):
    """Check if the API server is running"""
    try:
        response = httpx.get(f"{url}/health", timeout=5.0)
        return response.status_code == 200
    except Exception:
        return False


def start_server():
    """Start the API server in a separate process"""
    print("🚀 Starting API server...")
    
    # Get the path to api_server.py
    server_path = Path(__file__).parent / "AutomationWorkFlow" / "api_server.py"
    
    # Start server in a new process
    if sys.platform == "win32":
        process = subprocess.Popen(
            [sys.executable, str(server_path)],
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
    else:
        process = subprocess.Popen(
            [sys.executable, str(server_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
    
    # Wait for server to start
    print("⏳ Waiting for server to start...")
    for i in range(30):  # Wait up to 30 seconds
        time.sleep(1)
        if is_server_running():
            print("✅ Server started successfully!")
            return process
        print(f"   Waiting... ({i+1}/30)")
    
    print("❌ Server failed to start in time")
    return None


def run_examples():
    """Run the example usage script"""
    print("\n" + "=" * 60)
    print("Running Example API Calls")
    print("=" * 60 + "\n")
    
    example_path = Path(__file__).parent / "AutomationWorkFlow" / "example_usage.py"
    subprocess.run([sys.executable, str(example_path)])


def main():
    print("=" * 60)
    print("🎯 Automation Workflow Complete Demo")
    print("=" * 60)
    print()
    
    # Check if server is already running
    if is_server_running():
        print("✅ API server is already running!")
        print()
        choice = input("Do you want to run the examples? (y/n): ").strip().lower()
        if choice == 'y':
            run_examples()
        else:
            print("\n📚 Server is running at: http://localhost:8000")
            print("📖 Swagger UI: http://localhost:8000/docs")
            print("📘 ReDoc: http://localhost:8000/redoc")
    else:
        print("⚠️  API server is not running")
        print()
        choice = input("Do you want to start the server? (y/n): ").strip().lower()
        
        if choice == 'y':
            process = start_server()
            if process:
                print()
                print("📚 Server is running at: http://localhost:8000")
                print("📖 Swagger UI: http://localhost:8000/docs")
                print("📘 ReDoc: http://localhost:8000/redoc")
                print()
                
                run_choice = input("Do you want to run the examples now? (y/n): ").strip().lower()
                if run_choice == 'y':
                    run_examples()
                
                print("\n⚠️  Note: Server is running in a separate window.")
                print("   Close that window to stop the server.")
        else:
            print("\n📝 To start the server manually, run:")
            print("   python run_server.py")
            print("\n   Then run examples with:")
            print("   python AutomationWorkFlow/example_usage.py")
    
    print("\n" + "=" * 60)
    print("✨ Demo Complete!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Demo interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
