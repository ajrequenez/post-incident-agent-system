"""Script to run the FastAPI server."""

import sys
import os
from pathlib import Path

# Add parent directory to path so we can import api module
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import uvicorn

if __name__ == "__main__":
    # Change to project root directory
    os.chdir(project_root)
    
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Enable auto-reload for development
        log_level="info"
    )

