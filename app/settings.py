from pydantic_settings import BaseSettings, SettingsConfigDict
import os
from dotenv import load_dotenv
load_dotenv()  # Load environment variables from .env file

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    groq_api_key: str = os.getenv("GROQ_API_KEY")
    google_api_key: str = os.getenv("GOOGLE_API_KEY")
    primary_model: str = os.getenv("PRIMARY_MODEL")
    fallback_model_1: str = os.getenv("FALLBACK_MODEL_1")
    fallback_model_2: str = os.getenv("FALLBACK_MODEL_2")
    embedding_model: str = os.getenv("EMBEDDING_MODEL")
    mcp_server_url: str = os.getenv("MCP_SERVER_URL")
    database_url: str = os.getenv("DATABASE_URL")
    chroma_path: str = "./data/chroma"
    app_env: str = "development"

settings = Settings()
