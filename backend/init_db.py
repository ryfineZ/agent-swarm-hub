#!/usr/bin/env python3
"""
Agent Swarm Hub - Database Initialization Script

Run this script to initialize the database tables.
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import engine, Base, init_db
from app.models.models import Agent, Task, Message, Payment, AuditLog


def main():
    print("🚀 Initializing Agent Swarm Hub Database...")
    print()
    
    # Create all tables
    print("📦 Creating tables...")
    init_db()
    
    print("✅ Database initialized successfully!")
    print()
    print("Tables created:")
    print("  - agents")
    print("  - tasks")
    print("  - messages")
    print("  - payments")
    print("  - audit_logs")
    print()
    print("Database location: ./agent_swarm_hub.db")


if __name__ == "__main__":
    main()
