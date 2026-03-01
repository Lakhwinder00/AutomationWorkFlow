#!/usr/bin/env python
"""
Server launcher script

Run this to start the FastAPI server with Swagger documentation
"""

import os
import sys
from pathlib import Path

# Add AutomationWorkFlow to path
sys.path.insert(0, str(Path(__file__).parent / "AutomationWorkFlow"))

import uvicorn
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def main():
    """Launch the server"""
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    reload = os.getenv("ENVIRONMENT", "development") == "development"
    
    print("=" * 60)
    print("🚀 Starting Automation Workflow API Server")
    print("=" * 60)
    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"Environment: {os.getenv('ENVIRONMENT', 'development')}")
    print(f"Auto-reload: {reload}")
    print()
    print("📚 Documentation available at:")
    print(f"   Swagger UI: http://{host if host != '0.0.0.0' else 'localhost'}:{port}/docs")
    print(f"   ReDoc: http://{host if host != '0.0.0.0' else 'localhost'}:{port}/redoc")
    print(f"   OpenAPI JSON: http://{host if host != '0.0.0.0' else 'localhost'}:{port}/openapi.json")
    print("=" * 60)
    print()
    
    uvicorn.run(
        "api_server:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info"
    )


if __name__ == "__main__":
    main()
