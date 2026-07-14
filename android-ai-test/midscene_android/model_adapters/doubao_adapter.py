"""
豆包 (字节跳动) 模型适配器
兼容 doubao-vision-pro / doubao-vision-lite 等
"""
import requests
from typing import Dict, Any, Optional

from .base_adapter import BaseModelAdapter
from ..utils import logger


class DoubaoAdapter(BaseModelAdapter):
    """豆包适配器"""

    DEFAULT_API_URL = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"

    def __init__(
        self,
        api_key: str,
        model: str = "doubao-vision-pro-32k",
        api_url: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            api_key=api_key,
            api_url=api_url or self.DEFAULT_API_URL,
            model=model,
            **kwargs
        )

    def _call_api(self, messages: list) -> Dict[str, Any]:
        """调用豆包 API"""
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

    def _build_messages(self, image_base64: str, text: str, system_prompt: str) -> list:
        """豆包使用 content 数组格式"""
        return [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_base64}"}},
                    {"type": "text", "text": text}
                ]
            }
        ]

    def analyze_ui(self, image_base64: str, instruction: str, screen_width: int, screen_height: int) -> Dict[str, Any]:
        system_prompt = self._build_system_prompt(screen_width, screen_height)
        messages = self._build_messages(image_base64, f"请执行以下操作: {instruction}", system_prompt)

        response = self._call_api(messages)
        content = response["choices"][0]["message"]["content"]

        result = self._parse_json_response(content)
        logger.info(f"[Doubao] action={result.get('action')}, reasoning={result.get('reasoning', '')[:100]}")
        return result

    def query_ui(self, image_base64: str, question: str) -> str:
        system_prompt = "你是一个 Android UI 分析专家。请仔细观察手机屏幕截图，回答用户的问题。请直接给出答案。"
        messages = self._build_messages(image_base64, question, system_prompt)

        response = self._call_api(messages)
        return response["choices"][0]["message"]["content"].strip()

    def assert_ui(self, image_base64: str, assertion: str) -> bool:
        system_prompt = "你是一个 Android UI 测试断言专家。请判断截图中的界面状态是否符合用户描述。只返回 true 或 false。"
        messages = self._build_messages(image_base64, f"判断以下描述是否正确: {assertion}", system_prompt)

        response = self._call_api(messages)
        content = response["choices"][0]["message"]["content"].strip().lower()

        result = "true" in content or "是" in content or "正确" in content
        logger.info(f"[Doubao] 断言: {assertion} -> {result}")
        return result
