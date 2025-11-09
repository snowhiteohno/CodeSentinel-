"""
Main server file that runs both FastAPI backend and serves the React frontend.
"""
import os
import sys

# Add uvicorn if not already installed
try:
    import uvicorn
except ImportError:
    print("Installing uvicorn...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "uvicorn[standard]", "fastapi"])
    import uvicorn

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    uvicorn.run(
        "api_server:app",
        host="0.0.0.0",
        port=port,
        reload=True
    )
