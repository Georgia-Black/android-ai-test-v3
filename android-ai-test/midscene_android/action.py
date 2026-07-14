"""
动作解析与执行
将 AI 返回的操作指令转换为实际的设备操作
"""
from typing import Dict, Any

from .device import AndroidDevice
from .utils import logger


class ActionExecutor:
    """动作执行器"""

    def __init__(self, device: AndroidDevice):
        self.device = device

    def execute(self, action_result: Dict[str, Any]) -> bool:
        """
        执行 AI 返回的操作指令

        Args:
            action_result: AI 分析结果，格式:
                {
                    "action": "click|swipe|type|...",
                    "params": {...},
                    "reasoning": "..."
                }

        Returns:
            bool: 是否执行成功
        """
        action = action_result.get("action", "").lower()
        params = action_result.get("params", {})
        reasoning = action_result.get("reasoning", "")

        logger.info(f"执行操作: {action}, 参数: {params}")
        if reasoning:
            logger.info(f"AI 推理: {reasoning}")

        try:
            if action == "click":
                self._do_click(params)
            elif action == "long_click":
                self._do_long_click(params)
            elif action == "swipe":
                self._do_swipe(params)
            elif action == "scroll_up":
                self._do_scroll_up(params)
            elif action == "scroll_down":
                self._do_scroll_down(params)
            elif action == "type":
                self._do_type(params)
            elif action == "keyevent":
                self._do_keyevent(params)
            elif action == "wait":
                self._do_wait(params)
            elif action == "assert":
                # assert 在 agent 层处理
                return True
            elif action == "done":
                logger.info("任务完成")
                return True
            else:
                logger.warning(f"未知操作类型: {action}")
                return False

            return True
        except Exception as e:
            logger.error(f"操作执行失败: {e}")
            return False

    def _do_click(self, params: Dict[str, Any]):
        """点击操作"""
        x = int(params.get("x", 0))
        y = int(params.get("y", 0))
        self.device.tap(x, y)

    def _do_long_click(self, params: Dict[str, Any]):
        """长按操作"""
        x = int(params.get("x", 0))
        y = int(params.get("y", 0))
        duration = int(params.get("duration", 1000))
        # 使用 swipe 模拟长按（从同一点滑动到同一点）
        self.device.swipe(x, y, x, y, duration)

    def _do_swipe(self, params: Dict[str, Any]):
        """滑动操作"""
        x1 = int(params.get("x1", 0))
        y1 = int(params.get("y1", 0))
        x2 = int(params.get("x2", 0))
        y2 = int(params.get("y2", 0))
        duration = int(params.get("duration", 300))
        self.device.swipe(x1, y1, x2, y2, duration)

    def _do_scroll_up(self, params: Dict[str, Any]):
        """向上滚动（内容向上移动，手指从下往上滑）"""
        x = int(params.get("x", self.device.screen_width // 2))
        y = int(params.get("y", self.device.screen_height // 2))
        distance = int(params.get("distance", 500))

        start_y = y + distance // 2
        end_y = y - distance // 2
        self.device.swipe(x, start_y, x, end_y, 300)

    def _do_scroll_down(self, params: Dict[str, Any]):
        """向下滚动（内容向下移动，手指从上往下滑）"""
        x = int(params.get("x", self.device.screen_width // 2))
        y = int(params.get("y", self.device.screen_height // 2))
        distance = int(params.get("distance", 500))

        start_y = y - distance // 2
        end_y = y + distance // 2
        self.device.swipe(x, start_y, x, end_y, 300)

    def _do_type(self, params: Dict[str, Any]):
        """输入文本"""
        text = str(params.get("text", ""))
        if text:
            self.device.input_text(text)

    def _do_keyevent(self, params: Dict[str, Any]):
        """按键事件"""
        key = params.get("key", "KEYCODE_BACK")
        self.device.keyevent(key)

    def _do_wait(self, params: Dict[str, Any]):
        """等待"""
        import time
        seconds = float(params.get("seconds", 1))
        logger.info(f"等待 {seconds} 秒")
        time.sleep(seconds)
