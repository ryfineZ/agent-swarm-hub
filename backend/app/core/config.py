"""
Agent Swarm Hub - Configuration
"""
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """Application settings"""
    
    # App
    APP_NAME: str = "Agent Swarm Hub"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = "sqlite:///./agent_swarm_hub.db"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # WebSocket
    WS_HOST: str = "0.0.0.0"
    WS_PORT: int = 8000
    
    # Web3
    WEB3_PROVIDER_URL: str = "https://mainnet.infura.io/v3/YOUR_KEY"
    CONTRACT_ADDRESS: str = ""
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    
    # Agent
    MAX_AGENTS_PER_USER: int = 10
    MAX_SKILLS_PER_AGENT: int = 50
    
    # Task
    MAX_ACTIVE_TASKS: int = 100
    TASK_TIMEOUT_HOURS: int = 24
    
    # Payment
    PLATFORM_FEE_PERCENT: float = 5.0  # 5% platform fee
    MIN_PAYMENT_USD: float = 1.0
    
    class Config:
        env_file = ".env"


settings = Settings()
