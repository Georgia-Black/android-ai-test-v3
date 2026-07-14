"""
混合 AI Agent - uiautomator2 + AI 视觉融合
核心策略:
1. 标准控件操作优先走 uiautomator2（毫秒级）
2. uiautomator2 失败时自动回退到 AI 视觉（秒级）
3. AI 视觉结果可缓存，下次优先尝试 uiautomator2
"""
import time
import json
from typing import Optional, Dict, Any, List

from .hybrid_device import HybridDeviceController
from .vision import VisionModel
from .action import ActionExecutor
from .utils import logger, save_screenshot, image_bytes_to_base64


class HybridAndroidAgent:
    """
    混合 Android AI 测试 Agent

    使用示例:
        agent = HybridAndroidAgent()

        # 标准控件 - 自动走 uiautomator2（快）
        agent.click("设置")  # 通过文本点击
        agent.click("com.android.settings:id/title")  # 通过id点击

        # 复杂场景 - 自动回退到 AI（准）
        agent.ai_action("点击右上角的更多菜单")
        agent.ai_assert("页面上显示WiFi图标")
    """

    def __init__(
        self,
        device_serial: Optional[str] = None,
        model_provider: str = "kimi",
        model_api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        model_api_url: Optional[str] = None,
        uiauto_priority: bool = True,
        max_steps: int = 20,
        wait_between_actions: float = 1.0,
        **model_kwargs
    ):
        """
        初始化混合 Agent

        Args:
            device_serial: 设备序列号
            model_provider: AI 模型提供商
            model_api_key: AI 模型 API Key
            model_name: 模型名称
            model_api_url: 自定义 API 地址
            uiauto_priority: 是否优先使用 uiautomator2
            max_steps: AI 操作最大步数
            wait_between_actions: 操作间隔
            **model_kwargs: 模型额外参数
        """
        # 混合设备控制器
        self.device = HybridDeviceController(
            serial=device_serial,
            uiauto_priority=uiauto_priority
        )

        # AI 视觉模型
        self.vision = VisionModel(
            provider=model_provider,
            api_key=model_api_key,
            model=model_name,
            api_url=model_api_url,
            **model_kwargs
        )

        # 动作执行器（用于 AI 回退）
        self.executor = ActionExecutor(self.device)

        self.max_steps = max_steps
        self.wait_between_actions = wait_between_actions

        # 执行历史
        self.history: List[Dict[str, Any]] = []

        # AI 坐标缓存: {描述: (x, y)}，用于下次优先 uiautomator2 验证
        self._ai_coord_cache: Dict[str, Tuple[int, int]] = {}

        logger.info(f"混合 Agent 初始化完成 [uiautomator2优先={uiauto_priority}]")

    def _get_screenshot_base64(self) -> str:
        """获取截图"""
        image_bytes = self.device.screenshot()
        save_screenshot(image_bytes, prefix="step")
        return image_bytes_to_base64(image_bytes)

    # ==================== 快速操作（uiautomator2 优先）====================

    def click(self, target: str, timeout: float = 3.0) -> bool:
        """
        智能点击
        优先 uiautomator2，失败回退 AI
        """
        # 策略1: 检查缓存坐标
        if target in self._ai_coord_cache:
            x, y = self._ai_coord_cache[target]
            logger.info(f"[缓存] 点击: '{target}' -> ({x}, {y})")
            self.device.tap(x, y)
            time.sleep(self.wait_between_actions)
            return True

        # 策略2: uiautomator2 文本匹配
        if self.device.click_by_text(target, timeout=timeout):
            time.sleep(self.wait_between_actions)
            return True

        # 策略3: uiautomator2 id 匹配
        if self.device.click_by_id(target, timeout=timeout):
            time.sleep(self.wait_between_actions)
            return True

        # 策略4: uiautomator2 desc 匹配
        if self.device.click_by_desc(target, timeout=timeout):
            time.sleep(self.wait_between_actions)
            return True

        # 策略5: AI 视觉回退
        logger.info(f"[AI回退] uiautomator2 未找到 '{target}'，使用 AI 视觉")
        return self.ai_action(f"点击 '{target}'")

    def input(self, text: str, hint: Optional[str] = None) -> bool:
        """
        智能输入
        优先 uiautomator2，失败回退 AI
        """
        success, strategy = self.device.smart_input(text, hint=hint)
        if success:
            time.sleep(self.wait_between_actions)
            return True

        # AI 回退
        if hint:
            return self.ai_action(f"在 '{hint}' 输入框中输入 '{text}'")
        else:
            return self.ai_action(f"在输入框中输入 '{text}'")

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration: float = 0.3):
        """滑动"""
        self.device.swipe(x1, y1, x2, y2, duration)
        time.sleep(self.wait_between_actions)

    def scroll_up(self, distance: int = 500):
        """向上滚动"""
        self.device.scroll_up(distance)
        time.sleep(self.wait_between_actions)

    def scroll_down(self, distance: int = 500):
        """向下滚动"""
        self.device.scroll_down(distance)
        time.sleep(self.wait_between_actions)

    def keyevent(self, keycode: str):
        """按键"""
        self.device.keyevent(keycode)
        time.sleep(self.wait_between_actions)

    def go_back(self):
        """返回"""
        self.device.go_back()
        time.sleep(self.wait_between_actions)

    def go_home(self):
        """Home"""
        self.device.go_home()
        time.sleep(self.wait_between_actions)

    def open_app(self, package_name: str):
        """打开应用"""
        self.device.open_app(package_name)
        time.sleep(2)

    # ==================== AI 操作（视觉驱动）====================

    def ai_action(self, instruction: str, max_steps: Optional[int] = None) -> bool:
        """
        AI 智能操作 - 视觉驱动
        用于复杂场景、自定义 View、游戏等
        """
        steps = max_steps or self.max_steps
        logger.info(f"=" * 60)
        logger.info(f"[AI] 开始执行任务: {instruction}")
        logger.info(f"[AI] 最大步数: {steps}")

        for step in range(steps):
            logger.info(f"[AI] --- 第 {step + 1}/{steps} 步 ---")

            screenshot_b64 = self._get_screenshot_base64()

            try:
                # 增强上下文: 附加 uiautomator2 获取的可点击元素
                context = self._build_ai_context()

                action_result = self.vision.analyze_ui(
                    screenshot_b64,
                    instruction + context,
                    self.device.screen_width,
                    self.device.screen_height
                )
            except Exception as e:
                logger.error(f"[AI] 分析失败: {e}")
                return False

            self.history.append({
                "step": step + 1,
                "instruction": instruction,
                "action": action_result.get("action"),
                "params": action_result.get("params"),
                "reasoning": action_result.get("reasoning")
            })

            if action_result.get("action") == "done":
                logger.info("[AI] 任务已完成")
                return True

            # 执行操作并缓存坐标
            success = self._execute_with_cache(action_result, instruction)

            if not success:
                logger.warning(f"[AI] 第 {step + 1} 步执行失败，尝试重试")
                time.sleep(1)
                screenshot_b64 = self._get_screenshot_base64()
                try:
                    action_result = self.vision.analyze_ui(
                        screenshot_b64,
                        instruction,
                        self.device.screen_width,
                        self.device.screen_height
                    )
                    success = self._execute_with_cache(action_result, instruction)
                except Exception as e:
                    logger.error(f"[AI] 重试失败: {e}")

            if self.wait_between_actions > 0:
                time.sleep(self.wait_between_actions)

        logger.warning(f"[AI] 达到最大步数限制 ({steps})")
        return False

    def _build_ai_context(self) -> str:
        """
        构建 AI 上下文增强信息
        附加 uiautomator2 获取的界面元素信息，帮助 AI 更精准定位
        """
        context_parts = []

        # 获取可点击元素
        elements = self.device.get_clickable_elements()
        if elements:
            context_parts.append("\n[界面可点击元素列表]:")
            for i, elem in enumerate(elements[:15]):  # 限制数量避免 token 过多
                text = elem.get("text", "")
                desc = elem.get("desc", "")
                res_id = elem.get("resource_id", "")
                cx, cy = elem.get("center", (0, 0))

                parts = []
                if text:
                    parts.append(f"文本:'{text}'")
                if desc:
                    parts.append(f"描述:'{desc}'")
                if res_id:
                    parts.append(f"ID:'{res_id}'")

                if parts:
                    context_parts.append(f"  {i+1}. {', '.join(parts)} -> 中心坐标({cx},{cy})")

        # 获取当前包名
        try:
            if self.device._u2_available():
                pkg = self.device._u2.app_current()["package"]
                context_parts.append(f"\n[当前应用]: {pkg}")
        except:
            pass

        return "\n".join(context_parts) if context_parts else ""

    def _execute_with_cache(self, action_result: Dict[str, Any], instruction: str) -> bool:
        """执行操作并缓存坐标"""
        action = action_result.get("action", "").lower()
        params = action_result.get("params", {})

        # 缓存点击坐标
        if action == "click":
            x = int(params.get("x", 0))
            y = int(params.get("y", 0))
            # 缓存指令中的关键词到坐标
            self._ai_coord_cache[instruction] = (x, y)
            logger.info(f"[缓存] 记录坐标: '{instruction}' -> ({x}, {y})")

        return self.executor.execute(action_result)

    def ai_query(self, question: str) -> str:
        """AI 查询"""
        screenshot_b64 = self._get_screenshot_base64()
        return self.vision.query_ui(screenshot_b64, question)

    def ai_assert(self, assertion: str, retry: int = 1) -> bool:
        """AI 视觉断言"""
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

    # ==================== 混合断言（uiautomator2 + AI）====================

    def assert_element_exists(self, text: Optional[str] = None,
                               resource_id: Optional[str] = None,
                               desc: Optional[str] = None,
                               timeout: float = 3.0) -> bool:
        """
        断言元素存在
        优先 uiautomator2，失败回退 AI
        """
        # uiautomator2 检查
        if self.device._u2_available():
            try:
                if text:
                    elem = self.device._u2(text=text)
                elif resource_id:
                    elem = self.device._u2(resourceId=resource_id)
                elif desc:
                    elem = self.device._u2(description=desc)
                else:
                    return False

                if elem.exists(timeout=timeout):
                    return True
            except:
                pass

        # AI 回退
        target = text or resource_id or desc or "目标元素"
        return self.ai_assert(f"页面上存在 '{target}'")

    # ==================== 工具方法 ====================

    def get_history(self) -> List[Dict[str, Any]]:
        """获取执行历史"""
        return self.history.copy()

    def clear_history(self):
        """清空历史"""
        self.history.clear()

    def clear_cache(self):
        """清空 AI 坐标缓存"""
        self._ai_coord_cache.clear()
        logger.info("AI 坐标缓存已清空")

    def get_stats(self) -> Dict[str, Any]:
        """获取综合统计"""
        device_stats = self.device.get_stats()
        ai_count = sum(1 for h in self.history if h.get("action") != "done")

        return {
            "device_stats": device_stats,
            "ai_invocations": ai_count,
            "total_steps": len(self.history),
            "cached_coords": len(self._ai_coord_cache)
        }

    def print_stats(self):
        """打印统计信息"""
        self.device.print_stats()
        stats = self.get_stats()
        logger.info(f"AI 调用次数: {stats['ai_invocations']}")
        logger.info(f"缓存坐标数: {stats['cached_coords']}")
