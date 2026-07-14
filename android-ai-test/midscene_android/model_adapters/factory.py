"""
模型适配器工厂
根据配置自动创建对应的模型适配器
"""
import os
from typing import Dict, Any, Optional

from .base_adapter import BaseModelAdapter
from .kimi_adapter import KimiAdapter
from .openai_adapter import OpenAIAdapter
from .doubao_adapter import DoubaoAdapter
from .qwen_adapter import QwenAdapter
from .wenxin_adapter import WenxinAdapter


# 模型配置映射
MODEL_CONFIGS = {
    "kimi": {
        "adapter": KimiAdapter,
        "default_model": "kimi-latest",
        "default_url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "env_key": "KIMI_API_KEY"
    },
    "openai": {
        "adapter": OpenAIAdapter,
        "default_model": "gpt-4o",
        "default_url": "https://api.openai.com/v1/chat/completions",
        "env_key": "OPENAI_API_KEY"
    },
    "doubao": {
        "adapter": DoubaoAdapter,
        "default_model": "doubao-vision-pro-32k",
        "default_url": "https://ark.cn-beijing.volces.com/api/v3/chat/completions",
        "env_key": "DOUBAO_API_KEY"
    },
    "qwen": {
        "adapter": QwenAdapter,
        "default_model": "qwen-vl-max-latest",
        "default_url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
        "env_key": "QWEN_API_KEY"
    },
    "wenxin": {
        "adapter": WenxinAdapter,
        "default_model": "ernie-vil-3.0",
        "default_url": "https://qianfan.baidubce.com/v2/chat/completions",
        "env_key": "WENXIN_API_KEY"
    }
}


def create_adapter(
    provider: str,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    api_url: Optional[str] = None,
    **kwargs
) -> BaseModelAdapter:
    """
    创建模型适配器

    Args:
        provider: 模型提供商，可选: kimi, openai, doubao, qwen, wenxin
        api_key: API Key，默认从环境变量读取
        model: 模型名称，默认使用提供商推荐模型
        api_url: API 地址，默认使用提供商官方地址
        **kwargs: 其他参数（temperature, max_tokens, timeout 等）

    Returns:
        BaseModelAdapter: 模型适配器实例

    Example:
        >>> adapter = create_adapter("kimi", api_key="sk-ws-H.RXRHDPL.GAZK.MEYCIQCabK-qpZXJrEmstDECn0PrXtqSDUqsRkcljJMuk_FH3AIhAJz_8sac9S649AR_L_0T4IckhoAa9A8IrQnrHqFnOoQF")
        >>> adapter = create_adapter("openai", model="gpt-4o-mini")
        >>> adapter = create_adapter("doubao", api_url="自定义地址")
    """
    provider = provider.lower().strip()

    if provider not in MODEL_CONFIGS:
        raise ValueError(
            f"不支持的模型提供商: {provider}\n"
            f"支持的提供商: {', '.join(MODEL_CONFIGS.keys())}"
        )

    config = MODEL_CONFIGS[provider]

    # 获取 API Key
    if not api_key:
        api_key = os.getenv(config["env_key"])
        if not api_key:
            raise ValueError(
                f"未提供 {provider} 的 API Key\n"
                f"请设置环境变量 {config['env_key']} 或传入 api_key 参数"
            )

    # 使用默认模型
    if not model:
        model = config["default_model"]

    # 使用默认 URL
    if not api_url:
        api_url = config["default_url"]

    # 创建适配器
    adapter_class = config["adapter"]
    return adapter_class(
        api_key=api_key,
        model=model,
        api_url=api_url,
        **kwargs
    )


def list_providers() -> Dict[str, Dict[str, str]]:
    """列出所有支持的模型提供商"""
    return {
        name: {
            "default_model": config["default_model"],
            "default_url": config["default_url"],
            "env_key": config["env_key"]
        }
        for name, config in MODEL_CONFIGS.items()
    }
