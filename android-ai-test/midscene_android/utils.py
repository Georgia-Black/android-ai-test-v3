"""
工具函数
"""
import base64
import io
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from PIL import Image

from config.settings import SCREENSHOT_DIR, LOG_LEVEL, LOG_FORMAT

# 配置日志
logging.basicConfig(level=getattr(logging, LOG_LEVEL), format=LOG_FORMAT)
logger = logging.getLogger("midscene_android")


def ensure_dir(path: str) -> Path:
    """确保目录存在"""
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_screenshot(image_data: bytes, prefix: str = "screenshot") -> str:
    """保存截图并返回路径"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"{prefix}_{timestamp}.png"
    filepath = ensure_dir(SCREENSHOT_DIR) / filename

    # 压缩图片以控制大小
    img = Image.open(io.BytesIO(image_data))

    # 限制最大尺寸
    max_size = 1024
    if max(img.size) > max_size:
        ratio = max_size / max(img.size)
        new_size = (int(img.size[0] * ratio), int(img.size[1] * ratio))
        img = img.resize(new_size, Image.LANCZOS)

    img.save(filepath, "PNG", optimize=True)
    logger.info(f"截图已保存: {filepath}")
    return str(filepath)


def image_to_base64(image_path: str) -> str:
    """图片转 base64"""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def image_bytes_to_base64(image_data: bytes) -> str:
    """图片 bytes 转 base64"""
    return base64.b64encode(image_data).decode("utf-8")


def wait_for(seconds: float):
    """等待指定秒数"""
    time.sleep(seconds)


def generate_test_id() -> str:
    """生成测试唯一标识"""
    return datetime.now().strftime("%Y%m%d_%H%M%S_") + str(int(time.time() * 1000) % 1000)
