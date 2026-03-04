#!/usr/bin/env python3
"""
Agent Swarm Hub - Run Server

Run this script to start the FastAPI server.
"""
import sys
import os
import uvicorn

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    print("🚀 Starting Agent Swarm Hub...")
    print()
    print("📍 API: http://localhost:8000")
    print("📖 Docs: http://localhost:8000/docs")
    print("❤️  Health: http://localhost:8000/health")
    print()
    print("Press Ctrl+C to stop")
    print()
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    main()
