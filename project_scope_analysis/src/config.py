import os
from dotenv import load_dotenv

# Load from parent directory .env
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), '.env'))

class Config:
    AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
    AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
    AZURE_DEPLOYMENT_NAME = os.getenv("DEPLOYMENT_NAME") or os.getenv("AZURE_DEPLOYMENT_NAME")
    AZURE_OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2023-12-01-preview")

    if not AZURE_OPENAI_API_KEY or not AZURE_OPENAI_ENDPOINT:
        raise ValueError("Missing Azure OpenAI credentials in .env")

    # APIM / Robust Client Configuration
    AZURE_OPENAI_LM_API_ENDPOINT = os.getenv("AZURE_OPENAI_LM_API_ENDPOINT") or AZURE_OPENAI_ENDPOINT
    AZURE_OPENAI_LM_API_KEY = os.getenv("AZURE_OPENAI_LM_API_KEY") or AZURE_OPENAI_API_KEY
    AZURE_OPENAI_LM_API_VERSION = os.getenv("AZURE_OPENAI_LM_API_VERSION") or AZURE_OPENAI_API_VERSION
    AZURE_OPENAI_LM_API_DEPLOYMENT_NAME = os.getenv("AZURE_OPENAI_LM_API_DEPLOYMENT_NAME") or AZURE_DEPLOYMENT_NAME
    AZURE_OPENAI_LM_API_MODEL_NAME = os.getenv("AZURE_OPENAI_LM_API_MODEL_NAME") or "gpt-4-vision"

    # Retry Settings
    OPENAI_MAX_RETRIES = int(os.getenv("OPENAI_MAX_RETRIES", "9"))
    OPENAI_RETRY_INITIAL_DELAY = float(os.getenv("OPENAI_RETRY_INITIAL_DELAY", "2"))
    OPENAI_RETRY_MAX_DELAY = float(os.getenv("OPENAI_RETRY_MAX_DELAY", "300"))
    OPENAI_MAX_TOKENS = int(os.getenv("OPENAI_MAX_TOKENS", "4096"))
