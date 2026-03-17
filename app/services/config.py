import os


class AppConfig:
    def __init__(self) -> None:
        self.openai_api_key = os.getenv("OPENROUTER_API_KEY", "")
        self.openai_base_url = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
        self.openai_model = os.getenv("OPENROUTER_MODEL", "moonshotai/kimi-k2.5")
        self.openrouter_app_url = os.getenv("OPENROUTER_APP_URL", "http://localhost")
        self.openrouter_app_name = os.getenv("OPENROUTER_APP_NAME", "AIAgentByPython")
