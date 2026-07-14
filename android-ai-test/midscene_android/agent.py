"""
AI Agent 核心类
整合设备控制、视觉理解、动作执行
支持多模型切换和 Excel 数据驱动
"""
import time
from typing import Optional, Dict, Any, List

from .device import AndroidDevice
from .vision import VisionModel
from .action import ActionExecutor
from .utils import logger, save_screenshot, image_bytes_to_base64


class AndroidAgent:
    """
    Android AI 测试 Agent

    使用示例:
        # 使用 Kimi（默认）
        agent = AndroidAgent()

        # 使用 OpenAI
        agent = AndroidAgent(model_provider="openai", model_api_key="sk-xxx")

        # 使用通义千问
        agent = AndroidAgent(model_provider="qwen", model_api_key="sk-xxx")

        agent.ai_action("打开设置应用")
        agent.ai_assert("当前是设置页面")
    """

    def __init__(
        self,
        device_serial: Optional[str] = None,
        model_provider: str = "kimi",
        model_api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        model_api_url: Optional[str] = None,
        max_steps: int = 20,
        wait_between_actions: float = 1.0,
        **model_kwargs
    ):
        """
        初始化 Agent

        Args:
            device_serial: 设备序列号
            model_provider: 模型提供商 (kimi/openai/doubao/qwen/wenxin)
            model_api_key: 模型 API Key
            model_name: 模型名称
            model_api_url: 自定义 API 地址
            max_steps: 单条指令最大执行步数
            wait_between_actions: 每次操作后的等待时间
            **model_kwargs: 模型额外参数
        """
        self.device = AndroidDevice(serial=device_serial)
        self.vision = VisionModel(
            provider=model_provider,
            api_key=model_api_key,
            model=model_name,
            api_url=model_api_url,
            **model_kwargs
        )
        self.executor = ActionExecutor(self.device)
        self.max_steps = max_steps
        self.wait_between_actions = wait_between_actions

        # 执行历史
        self.history: List[Dict[str, Any]] = []

        logger.info(f"Android Agent 初始化完成 [模型: {model_provider}]")

    def _get_screenshot_base64(self) -> str:
        """获取当前截图并转为 base64"""
        image_bytes = self.device.screenshot()
        save_screenshot(image_bytes, prefix="step")
        return image_bytes_to_base64(image_bytes)

    def ai_action(self, instruction: str, max_steps: Optional[int] = None) -> bool:
        """执行 AI 操作指令"""
        steps = max_steps or self.max_steps
        logger.info(f"=" * 60)
        logger.info(f"开始执行任务: {instruction}")
        logger.info(f"最大步数: {steps}")

        for step in range(steps):
            logger.info(f"--- 第 {step + 1}/{steps} 步 ---")

            screenshot_b64 = self._get_screenshot_base64()

            try:
                action_result = self.vision.analyze_ui(
                    screenshot_b64,
                    instruction,
                    self.device.screen_width,
                    self.device.screen_height
                )
            except Exception as e:
                logger.error(f"AI 分析失败: {e}")
                return False

            self.history.append({
                "step": step + 1,
                "instruction": instruction,
                "action": action_result.get("action"),
                "params": action_result.get("params"),
                "reasoning": action_result.get("reasoning")
            })

            if action_result.get("action") == "done":
                logger.info("任务已完成")
                return True

            success = self.executor.execute(action_result)
            if not success:
                logger.warning(f"第 {step + 1} 步执行失败，尝试重试")
                time.sleep(1)
                screenshot_b64 = self._get_screenshot_base64()
                try:
                    action_result = self.vision.analyze_ui(
                        screenshot_b64,
                        instruction,
                        self.device.screen_width,
                        self.device.screen_height
                    )
                    success = self.executor.execute(action_result)
                except Exception as e:
                    logger.error(f"重试失败: {e}")

            if self.wait_between_actions > 0:
                time.sleep(self.wait_between_actions)

        logger.warning(f"达到最大步数限制 ({steps})，任务可能未完成")
        return False

    def ai_query(self, question: str) -> str:
        """查询 UI 信息"""
        screenshot_b64 = self._get_screenshot_base64()
        return self.vision.query_ui(screenshot_b64, question)

    def ai_assert(self, assertion: str, retry: int = 1) -> bool:
        """视觉断言"""
        for attempt in range(retry + 1):
            screenshot_b64 = self._get_screenshot_base64()
            result = self.vision.assert_ui(screenshot_b64, assertion)

            if result:
                return True

            if attempt < retry:
                logger.info(f"断言失败，等待后重试 ({attempt + 1}/{retry})")
                time.sleep(2)

        logger.error(f"断言失败: {assertion}")
        return False

    def tap(self, x: int, y: int):
        """直接点击坐标"""
        self.device.tap(x, y)
        time.sleep(self.wait_between_actions)

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration: int = 300):
        """直接滑动"""
        self.device.swipe(x1, y1, x2, y2, duration)
        time.sleep(self.wait_between_actions)

    def input_text(self, text: str):
        """直接输入文本"""
        self.device.input_text(text)
        time.sleep(self.wait_between_actions)

    def keyevent(self, keycode: str):
        """直接发送按键"""
        self.device.keyevent(keycode)
        time.sleep(self.wait_between_actions)

    def go_back(self):
        """返回键"""
        self.device.go_back()
        time.sleep(self.wait_between_actions)

    def go_home(self):
        """Home 键"""
        self.device.go_home()
        time.sleep(self.wait_between_actions)

    def open_app(self, package_name: str):
        """打开应用"""
        self.device.open_app(package_name)
        time.sleep(2)

    def get_history(self) -> List[Dict[str, Any]]:
        """获取执行历史"""
        return self.history.copy()

    def clear_history(self):
        """清空执行历史"""
        self.history.clear()
