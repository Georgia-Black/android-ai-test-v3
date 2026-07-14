"""
Kimi 模型适配器
"""
import requests
from typing import Dict, Any

from .base_adapter import BaseModelAdapter
from ..utils import logger


class KimiAdapter(BaseModelAdapter):
    """Kimi (Moonshot) 适配器"""

    DEFAULT_API_URL = "https://api.moonshot.cn/v1/chat/completions"

    def __init__(self, api_key: str, model: str = "kimi-latest", **kwargs):
        super().__init__(
            api_key=api_key,
            api_url=kwargs.get("api_url", self.DEFAULT_API_URL),
            model=model,
            **{k: v for k, v in kwargs.items() if k != "api_url"}
        )

    def _call_api(self, messages: list) -> Dict[str, Any]:
        """调用 Kimi API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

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
        logger.info(f"[Kimi] action={result.get('action')}, reasoning={result.get('reasoning', '')[:100]}")
        return result

    def query_ui(self, image_base64: str, question: str) -> str:
        system_prompt = "你是一个 Android UI 分析专家。请仔细观察手机屏幕截图，回答用户的问题。请直接给出答案，不要添加多余的解释。"
        messages = self._build_messages(image_base64, question, system_prompt)

        response = self._call_api(messages)
        return response["choices"][0]["message"]["content"].strip()

    def assert_ui(self, image_base64: str, assertion: str) -> bool:
        system_prompt = "你是一个 Android UI 测试断言专家。请判断截图中的界面状态是否符合用户描述。只返回 true 或 false，不要其他内容。"
        messages = self._build_messages(image_base64, f"判断以下描述是否正确: {assertion}", system_prompt)

        response = self._call_api(messages)
        content = response["choices"][0]["message"]["content"].strip().lower()

        result = "true" in content or "是" in content or "正确" in content
        logger.info(f"[Kimi] 断言: {assertion} -> {result}")
        return result
