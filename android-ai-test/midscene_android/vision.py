"""
视觉模型接口 - 适配器模式
通过工厂自动创建对应模型适配器
"""
from typing import Dict, Any, Optional

from .model_adapters.factory import create_adapter, list_providers
from .utils import logger


class VisionModel:
    """
    视觉模型统一接口
    底层通过适配器工厂自动切换不同模型
    """

    def __init__(
        self,
        provider: str = "kimi",
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        api_url: Optional[str] = None,
        **kwargs
    ):
        """
        初始化视觉模型

        Args:
            provider: 模型提供商，可选: kimi, openai, doubao, qwen, wenxin
            api_key: API Key
            model: 模型名称
            api_url: 自定义 API 地址
            **kwargs: 额外参数
        """
        self.adapter = create_adapter(
            provider=provider,
            api_key=api_key,
            model=model,
            api_url=api_url,
            **kwargs
        )
        self.provider = provider
        logger.info(f"视觉模型初始化完成: {provider} / {self.adapter.model}")

    def analyze_ui(self, image_base64: str, instruction: str, screen_width: int, screen_height: int) -> Dict[str, Any]:
        """分析 UI 截图并生成操作指令"""
        return self.adapter.analyze_ui(image_base64, instruction, screen_width, screen_height)

    def query_ui(self, image_base64: str, question: str) -> str:
        """查询 UI 信息"""
        return self.adapter.query_ui(image_base64, question)

    def assert_ui(self, image_base64: str, assertion: str) -> bool:
        """视觉断言"""
        return self.adapter.assert_ui(image_base64, assertion)

    @staticmethod
    def list_supported_providers() -> Dict[str, Dict[str, str]]:
        """列出所有支持的模型提供商"""
        return list_providers()
