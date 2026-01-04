import json
import logging
import time
from typing import List, Tuple
from json import JSONDecodeError
from tenacity import (
    retry, stop_after_attempt, wait_exponential_jitter,
    retry_if_exception_type, before_sleep_log
)
from pydantic import ValidationError
import httpx
import openai
from openai import AsyncAzureOpenAI
from .config import Config
from .models import DocumentAnalysis
from .prompts import get_system_prompt

logger = logging.getLogger(__name__)

class TransientError(Exception):
    """Marker exception to signal retry-worthy transient errors."""
    pass

class VisionClient:
    def __init__(self):
        # Use direct configuration like the sample
        self.endpoint = Config.AZURE_OPENAI_LM_API_ENDPOINT
        # Handle string vs Pydantic SecretStr if applicable (assuming string here based on config)
        self.api_key = Config.AZURE_OPENAI_LM_API_KEY 
        self.api_version = Config.AZURE_OPENAI_LM_API_VERSION
        self.deployment = Config.AZURE_OPENAI_LM_API_DEPLOYMENT_NAME
        self.model_name = Config.AZURE_OPENAI_LM_API_MODEL_NAME

        # Initialize client once
        self.client = self._initialize_client()

    def _initialize_client(self):
        """Initialize Azure OpenAI client directly"""
        logger.info(f"Initializing Azure OpenAI client for endpoint: {self.endpoint}")
        return AsyncAzureOpenAI(
            api_key=self.api_key,
            api_version=self.api_version,
            azure_endpoint=self.endpoint,
            max_retries=0  # We handle retries at higher level
        )

    @retry(
        reraise=True,
        stop=stop_after_attempt(getattr(Config, 'OPENAI_MAX_RETRIES', 9)),
        wait=wait_exponential_jitter(
            initial=getattr(Config, 'OPENAI_RETRY_INITIAL_DELAY', 2),
            max=getattr(Config, 'OPENAI_RETRY_MAX_DELAY', 300)
        ),
        retry=retry_if_exception_type(TransientError),
        before_sleep=before_sleep_log(logger, logging.WARNING)
    )
    async def analyze_document_packet(self, base64_images: List[str]) -> Tuple[DocumentAnalysis, dict, float]:
        """
        Analyze multi-page document packet and extract analysis with retry logic.
        Returns:
            tuple[DocumentAnalysis, dict, float]: Extracted content, token usage, elapsed time
        """
        start_time = time.perf_counter()
        logger.info(f"Starting vision analysis for packet of {len(base64_images)} pages...")

        schema = DocumentAnalysis.model_json_schema()
        schema_json = json.dumps(schema, indent=2)

        # Use prompts from prompts.py as in multi_page_extraction/client.py
        system_message = get_system_prompt(schema_json)

        try:
            # Prepare Multi-Page Payload
            user_content = [
                {"type": "text", "text": "Analyze these pages as a single document packet. Extract detection, quality, and field counts layout."}
            ]
            for img in base64_images:
                user_content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{img}"
                    }
                })

            messages = [
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_content}
            ]

            # Log request details
            logger.debug(f"Request deployment: {self.deployment}")

            # Make the API call
            response = await self.client.chat.completions.create(
                model=self.deployment,
                messages=messages,
                max_tokens=getattr(Config, 'OPENAI_MAX_TOKENS', 4096),
                temperature=0.0,
                response_format={"type": "json_object"}
            )

        except httpx.HTTPStatusError as he:
            status_code = he.response.status_code
            logger.error(f"HTTPStatusError: {he}")
            if status_code == 429 or (500 <= status_code <= 599):
                raise TransientError(f"HTTP {status_code}") from he
            raise
        except (httpx.ConnectError, httpx.TimeoutException) as hhe:
            logger.error(f"Connection error: {hhe}")
            raise TransientError(str(hhe)) from hhe
        except openai.RateLimitError as e:
            logger.error(f"OpenAI rate limit: {e}")
            raise TransientError(str(e)) from e
        except openai.InternalServerError as e:
            logger.error(f"OpenAI internal error: {e}")
            raise TransientError(str(e)) from e
        except openai.APIConnectionError as e:
            logger.error(f"OpenAI API connection error: {e}")
            raise TransientError(str(e)) from e
        except openai.APIError as e:
            logger.error(f"OpenAI API error: {e}")
            if getattr(e, 'status_code', None) in [429] or (500 <= getattr(e, 'status_code', 0) <= 599):
                raise TransientError(str(e)) from e
            raise
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            raise

        # Parse and validate response
        content = ""
        try:
            content = response.choices[0].message.content
            document_analysis = DocumentAnalysis.model_validate_json(content)
        except JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}")
            logger.error(f"Raw content: {content[:500] if content else 'None'}")
            raise TransientError(str(e)) from e
        except ValidationError as e:
            logger.error(f"Pydantic validation error: {e}")
            logger.error(f"Raw content: {content[:500] if content else 'None'}")
            raise TransientError(str(e)) from e

        # Timing and Usage
        elapsed_time = time.perf_counter() - start_time
        usage = response.usage
        token_usage = {
            "input_tokens": usage.prompt_tokens if usage else 0,
            "completion_tokens": usage.completion_tokens if usage else 0,
            "total_tokens": usage.total_tokens if usage else 0,
            "elapsed_time": elapsed_time
        }

        logger.info(f"Analysis completed in {elapsed_time:.2f} seconds")
        return document_analysis, token_usage, elapsed_time