"""
多模型适配器
支持 Kimi、OpenAI、豆包、文心、千问等
"""
from .base_adapter import BaseModelAdapter
from .kimi_adapter import KimiAdapter
from .openai_adapter import OpenAIAdapter
from .doubao_adapter import DoubaoAdapter
from .qwen_adapter import QwenAdapter
from .wenxin_adapter import WenxinAdapter

__all__ = [
    "BaseModelAdapter",
    "KimiAdapter", 
    "OpenAIAdapter",
    "DoubaoAdapter",
    "QwenAdapter",
    "WenxinAdapter"
]
