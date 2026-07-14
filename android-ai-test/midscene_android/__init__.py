"""
Android AI 视觉测试框架 - Midscene for Android
支持多模型 (Kimi/OpenAI/豆包/千问/文心) + uiautomator2 融合 + Excel 数据驱动
"""
from .agent import AndroidAgent
from .hybrid_agent import HybridAndroidAgent
from .hybrid_device import HybridDeviceController
from .device import AndroidDevice
from .vision import VisionModel
from .action import ActionExecutor
from .model_adapters.factory import create_adapter, list_providers
from .data_driver.excel_reader import ExcelTestCaseReader, TestCaseWriter
from .data_driver.test_executor import ExcelTestExecutor
from .data_driver.report_generator import TestReportGenerator

__version__ = "3.0.0"
__all__ = [
    "AndroidAgent",
    "HybridAndroidAgent",
    "HybridDeviceController",
    "AndroidDevice",
    "VisionModel",
    "ActionExecutor",
    "create_adapter",
    "list_providers",
    "ExcelTestCaseReader",
    "TestCaseWriter",
    "ExcelTestExecutor",
    "TestReportGenerator"
]
