"""
Central application configuration.

Everything the rest of the app needs to know about its environment is
read once, here, from environment variables / a .env file. No other
module should call os.getenv directly — import `settings` instead.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- App ---
    app_name: str = "AI Sales Platform"
    environment: str = "development"
    secret_key: str = "demo-secret-key-change-in-production"
    access_token_expire_minutes: int = 1440

    # --- Database ---
    database_url: str = "sqlite:///./sales_platform.db"

    # --- AI provider abstraction ---
    ai_provider: str = "mock"
    ai_model: str = "gpt-4o-mini"
    openai_api_key: str = ""
    anthropic_api_key: str = ""
    gemini_api_key: str = ""
    groq_api_key: str = ""
    openrouter_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    # --- Channel providers ---
    voice_provider: str = "simulated"
    whatsapp_provider: str = "simulated"
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_number: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
