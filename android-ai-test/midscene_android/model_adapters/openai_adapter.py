"""
OpenAI / Azure OpenAI 模型适配器
兼容 GPT-4o / GPT-4o-mini / GPT-4-turbo 等
"""
import requests
from typing import Dict, Any, Optional

from .base_adapter import BaseModelAdapter
from ..utils import logger


class OpenAIAdapter(BaseModelAdapter):
    """OpenAI 适配器"""

    DEFAULT_API_URL = "https://api.openai.com/v1/chat/completions"

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o",
        api_url: Optional[str] = None,
        organization: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            api_key=api_key,
            api_url=api_url or self.DEFAULT_API_URL,
            model=model,
            **kwargs
        )
        self.organization = organization

    def _call_api(self, messages: list) -> Dict[str, Any]:
        """调用 OpenAI API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        if self.organization:
            headers["OpenAI-Organization"] = self.organization

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens
        }

        response = requests.post(
            self.api_url,
            headers=headers,
            json=payload,
            timeout=self.timeout
        )
        response.raise_for_status()
        return response.json()

    def analyze_ui(self, image_base64: str, instruction: str, screen_width: int, screen_height: int) -> Dict[str, Any]:
        system_prompt = self._build_system_prompt(screen_width, screen_height)
        messages = self._build_messages(image_base64, f"请执行以下操作: {instruction}", system_prompt)

        response = self._call_api(messages)
        content = response["choices"][0]["message"]["content"]

        result = self._parse_json_response(content)
        logger.info(f"[OpenAI] action={result.get('action')}, reasoning={result.get('reasoning', '')[:100]}")
        return result

    def query_ui(self, image_base64: str, question: str) -> str:
        system_prompt = "You are an Android UI analysis expert. Please analyze the phone screen screenshot and answer the user's question. Be concise."
        messages = self._build_messages(image_base64, question, system_prompt)

        response = self._call_api(messages)
        return response["choices"][0]["message"]["content"].strip()

    def assert_ui(self, image_base64: str, assertion: str) -> bool:
        system_prompt = "You are an Android UI testing assertion expert. Determine if the screenshot matches the user's description. Reply with only 'true' or 'false'."
        messages = self._build_messages(image_base64, f"Is this correct: {assertion}?", system_prompt)

        response = self._call_api(messages)
        content = response["choices"][0]["message"]["content"].strip().lower()

        result = "true" in content or "yes" in content
        logger.info(f"[OpenAI] 断言: {assertion} -> {result}")
        return result
