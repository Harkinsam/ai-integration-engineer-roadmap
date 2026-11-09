import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Load .env into os.environ for LangChain/LangSmith and libraries that read os.environ directly
load_dotenv(override=True)

# Pop project variables so they do not conflict with the Agent dashboard address
os.environ.pop("LANGSMITH_PROJECT", None)
os.environ.pop("LANGCHAIN_PROJECT", None)

if os.getenv("LANGSMITH_TRACING") == "true" or os.getenv("LANGCHAIN_TRACING_V2") == "true":
    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGSMITH_TRACING"] = "true"
if api_key := (os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGCHAIN_API_KEY")):
    os.environ["LANGCHAIN_API_KEY"] = api_key
    os.environ["LANGSMITH_API_KEY"] = api_key
if agent_id := os.getenv("LANGSMITH_AGENT_ID"):
    os.environ["LANGSMITH_AGENT_ID"] = agent_id
    os.environ["LANGSMITH_AGENT_ENVIRONMENT"] = os.getenv("LANGSMITH_AGENT_ENVIRONMENT", "local")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Mentorship Lab API"
    debug: bool = False
    app_env: str = "development"

    database_url: str = "mysql+aiomysql://root:Password%401@localhost:3306/mentorship_lab"
    db_echo: bool = False

    app_port: int = int(os.getenv("PORT") or os.getenv("APP_PORT") or 8000)
    app_host: str = os.getenv("APP_HOST", "0.0.0.0")
    app_base_url: str = os.getenv("APP_BASE_URL", "http://127.0.0.1:8000")

    # Payment (test mode only)
    stripe_secret_key: str | None = None
    flutterwave_secret_key: str | None = None
    flutterwave_public_key: str | None = None
    flutterwave_encryption_key: str | None = None
    flutterwave_webhook_secret: str | None = None
    flutterwave_base_url: str = "https://api.flutterwave.com/v3"
    flutterwave_webhook_url: str | None = None
    flutterwave_callback_url: str | None = None

    # LLM Configuration
    llm_provider: str = "ollama"
    ollama_model: str = "llama3.1"
    groq_api_key: str | None = None
    groq_model: str = "llama3-8b-8192"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    google_api_key: str | None = "AQ.Ab8RN6Ju7GKqVkM8e_rM4s3q1IdOwFatxW4a7R5me6ynF3qgvA"
    gemini_model: str = "gemini-3.5-flash-lite"
    huggingfacehub_api_token: str | None = None
    hf_model: str | None = None


settings = Settings()