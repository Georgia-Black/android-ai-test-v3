"""
Android AI 测试框架配置
"""
import os

# 模型配置
MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "kimi")  # kimi/openai/doubao/qwen/wenxin
MODEL_API_KEY = os.getenv("MODEL_API_KEY", "")
MODEL_NAME = os.getenv("MODEL_NAME", "")  # 留空使用默认模型
MODEL_API_URL = os.getenv("MODEL_API_URL", "")  # 留空使用默认地址

# 设备配置
DEVICE_SERIAL = os.getenv("DEVICE_SERIAL", None)
SCREENSHOT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "screenshots")
REPORT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "reports")

# 截图配置
SCREENSHOT_QUALITY = 80
SCREENSHOT_MAX_SIZE = 1024

# 超时配置
MODEL_TIMEOUT = 60
ADB_TIMEOUT = 10
ACTION_RETRY = 3

# 日志配置
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
