"""
混合设备控制器 - uiautomator2 + AI 视觉融合
策略: 
1. 优先使用 uiautomator2 快速定位标准控件
2. uiautomator2 失败时回退到 AI 视觉
3. 复杂场景(游戏/Canvas/自定义View)直接使用 AI
"""
import time
from typing import Optional, Tuple, Dict, Any, List

from .utils import logger


class HybridDeviceController:
    """
    混合设备控制器
    融合 uiautomator2 的高效性和 AI 视觉的灵活性
    """

    def __init__(self, serial: Optional[str] = None, uiauto_priority: bool = True):
        """
        初始化混合控制器

        Args:
            serial: 设备序列号
            uiauto_priority: 是否优先使用 uiautomator2
        """
        self.serial = serial
        self.uiauto_priority = uiauto_priority

        # 初始化 uiautomator2
        self._u2 = None
        self._init_uiautomator2()

        # 初始化 adb 设备（作为后备）
        self._adb_device = None
        self._init_adb()

        # 屏幕尺寸
        self.screen_width, self.screen_height = self._get_screen_size()

        # 统计信息
        self.stats = {
            "u2_success": 0,
            "u2_fail": 0,
            "ai_fallback": 0,
            "adb_fallback": 0
        }

        logger.info(f"混合控制器初始化完成 [uiautomator2优先={uiauto_priority}]")

    def _init_uiautomator2(self):
        """初始化 uiautomator2"""
        try:
            import uiautomator2 as u2
            if self.serial:
                self._u2 = u2.connect(self.serial)
            else:
                self._u2 = u2.connect()
            logger.info("uiautomator2 连接成功")
        except ImportError:
            logger.warning("uiautomator2 未安装，将使用纯 adb 模式")
            logger.warning("安装命令: pip install uiautomator2")
        except Exception as e:
            logger.warning(f"uiautomator2 连接失败: {e}，将使用纯 adb 模式")

    def _init_adb(self):
        """初始化 adb 后备"""
        try:
            from .device import AndroidDevice
            self._adb_device = AndroidDevice(serial=self.serial)
            logger.info("adb 设备连接成功")
        except Exception as e:
            logger.error(f"adb 连接失败: {e}")

    def _get_screen_size(self) -> Tuple[int, int]:
        """获取屏幕尺寸"""
        if self._u2:
            info = self._u2.info
            return info["displayWidth"], info["displayHeight"]
        elif self._adb_device:
            return self._adb_device.get_screen_size()
        else:
            raise RuntimeError("无法获取屏幕尺寸")

    def _u2_available(self) -> bool:
        """检查 uiautomator2 是否可用"""
        if self._u2 is None:
            return False
        try:
            # 简单健康检查
            _ = self._u2.info
            return True
        except:
            return False

    # ==================== 截图 ====================

    def screenshot(self) -> bytes:
        """截图"""
        if self._u2_available():
            import io
            pil_img = self._u2.screenshot()
            buf = io.BytesIO()
            pil_img.save(buf, format="PNG")
            return buf.getvalue()
        else:
            return self._adb_device.screenshot()

    # ==================== 点击操作 ====================

    def click_by_text(self, text: str, timeout: float = 3.0) -> bool:
        """
        通过文本点击元素
        优先 uiautomator2，失败时返回 False（由 AI 处理）
        """
        if not self.uiauto_priority or not self._u2_available():
            return False

        try:
            elem = self._u2(text=text)
            if elem.exists(timeout=timeout):
                elem.click()
                self.stats["u2_success"] += 1
                logger.info(f"[u2] 点击文本元素: '{text}'")
                return True
            else:
                self.stats["u2_fail"] += 1
                logger.info(f"[u2] 未找到文本元素: '{text}'")
                return False
        except Exception as e:
            self.stats["u2_fail"] += 1
            logger.warning(f"[u2] 点击失败: {e}")
            return False

    def click_by_desc(self, desc: str, timeout: float = 3.0) -> bool:
        """通过 content-desc 点击"""
        if not self.uiauto_priority or not self._u2_available():
            return False

        try:
            elem = self._u2(description=desc)
            if elem.exists(timeout=timeout):
                elem.click()
                self.stats["u2_success"] += 1
                logger.info(f"[u2] 点击desc元素: '{desc}'")
                return True
            else:
                self.stats["u2_fail"] += 1
                return False
        except Exception as e:
            self.stats["u2_fail"] += 1
            logger.warning(f"[u2] 点击desc失败: {e}")
            return False

    def click_by_id(self, resource_id: str, timeout: float = 3.0) -> bool:
        """通过 resource-id 点击"""
        if not self.uiauto_priority or not self._u2_available():
            return False

        try:
            elem = self._u2(resourceId=resource_id)
            if elem.exists(timeout=timeout):
                elem.click()
                self.stats["u2_success"] += 1
                logger.info(f"[u2] 点击id元素: '{resource_id}'")
                return True
            else:
                self.stats["u2_fail"] += 1
                return False
        except Exception as e:
            self.stats["u2_fail"] += 1
            logger.warning(f"[u2] 点击id失败: {e}")
            return False

    def click_by_xpath(self, xpath: str, timeout: float = 3.0) -> bool:
        """通过 XPath 点击"""
        if not self.uiauto_priority or not self._u2_available():
            return False

        try:
            elem = self._u2.xpath(xpath)
            if elem.exists:
                elem.click()
                self.stats["u2_success"] += 1
                logger.info(f"[u2] 点击xpath元素: '{xpath}'")
                return True
            else:
                self.stats["u2_fail"] += 1
                return False
        except Exception as e:
            self.stats["u2_fail"] += 1
            logger.warning(f"[u2] 点击xpath失败: {e}")
            return False

    def tap(self, x: int, y: int):
        """直接点击坐标"""
        if self._u2_available():
            self._u2.click(x, y)
        else:
            self._adb_device.tap(x, y)
        logger.info(f"点击坐标: ({x}, {y})")

    # ==================== 输入操作 ====================

    def input_text(self, text: str, clear: bool = True) -> bool:
        """
        输入文本
        优先使用 uiautomator2 的 focused 元素输入，失败用 adb
        """
        if self._u2_available():
            try:
                # 尝试找到当前焦点的输入框
                focused = self._u2(focused=True)
                if focused.exists:
                    if clear:
                        focused.clear_text()
                    focused.set_text(text)
                    self.stats["u2_success"] += 1
                    logger.info(f"[u2] 输入文本: '{text}'")
                    return True
            except Exception as e:
                logger.warning(f"[u2] 输入失败: {e}")

        # 回退到 adb
        self.stats["adb_fallback"] += 1
        self._adb_device.input_text(text)
        return True

    # ==================== 滑动操作 ====================

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration: float = 0.3):
        """滑动"""
        if self._u2_available():
            self._u2.swipe(x1, y1, x2, y2, duration=duration)
        else:
            self._adb_device.swipe(x1, y1, x2, y2, int(duration * 1000))
        logger.info(f"滑动: ({x1},{y1}) -> ({x2},{y2})")

    def scroll_up(self, distance: int = 500):
        """向上滚动"""
        x = self.screen_width // 2
        y = self.screen_height // 2
        self.swipe(x, y + distance // 2, x, y - distance // 2)

    def scroll_down(self, distance: int = 500):
        """向下滚动"""
        x = self.screen_width // 2
        y = self.screen_height // 2
        self.swipe(x, y - distance // 2, x, y + distance // 2)

    # ==================== 按键操作 ====================

    def keyevent(self, keycode: str):
        """发送按键"""
        if self._u2_available():
            # uiautomator2 keyevent 映射
            key_map = {
                "KEYCODE_BACK": "back",
                "KEYCODE_HOME": "home",
                "KEYCODE_ENTER": "enter",
                "KEYCODE_MENU": "menu",
                "KEYCODE_POWER": "power",
                "KEYCODE_VOLUME_UP": "volume_up",
                "KEYCODE_VOLUME_DOWN": "volume_down",
            }
            u2_key = key_map.get(keycode, keycode)
            self._u2.press(u2_key)
        else:
            self._adb_device.keyevent(keycode)
        logger.info(f"按键: {keycode}")

    def go_back(self):
        """返回"""
        self.keyevent("KEYCODE_BACK")

    def go_home(self):
        """Home"""
        self.keyevent("KEYCODE_HOME")

    # ==================== 应用操作 ====================

    def open_app(self, package_name: str):
        """打开应用"""
        if self._u2_available():
            self._u2.app_start(package_name)
        else:
            self._adb_device.open_app(package_name)
        logger.info(f"打开应用: {package_name}")
        time.sleep(2)

    def install_app(self, apk_path: str):
        """安装 APK"""
        if self._u2_available():
            self._u2.app_install(apk_path)
        else:
            self._adb_device.install_app(apk_path)
        logger.info(f"安装应用: {apk_path}")

    def is_app_installed(self, package_name: str) -> bool:
        """检查应用是否安装"""
        if self._u2_available():
            return self._u2.app_info(package_name) is not None
        else:
            return self._adb_device.is_app_installed(package_name)

    # ==================== 元素查询（供 AI 决策使用）====================

    def dump_hierarchy(self) -> str:
        """获取 UI 层级 XML"""
        if self._u2_available():
            return self._u2.dump_hierarchy()
        else:
            return self._adb_device.dump_ui_hierarchy()

    def get_element_bounds(self, text: Optional[str] = None, 
                           resource_id: Optional[str] = None,
                           desc: Optional[str] = None) -> Optional[Tuple[int, int, int, int]]:
        """
        获取元素边界坐标 (left, top, right, bottom)
        用于 AI 验证或精确点击
        """
        if not self._u2_available():
            return None

        try:
            if text:
                elem = self._u2(text=text)
            elif resource_id:
                elem = self._u2(resourceId=resource_id)
            elif desc:
                elem = self._u2(description=desc)
            else:
                return None

            if elem.exists:
                bounds = elem.info["bounds"]
                return (
                    bounds["left"],
                    bounds["top"],
                    bounds["right"],
                    bounds["bottom"]
                )
        except Exception as e:
            logger.warning(f"获取元素边界失败: {e}")

        return None

    def get_clickable_elements(self) -> List[Dict[str, Any]]:
        """
        获取所有可点击元素列表
        用于 AI 上下文增强
        """
        if not self._u2_available():
            return []

        elements = []
        try:
            xml = self.dump_hierarchy()
            import xml.etree.ElementTree as ET
            root = ET.fromstring(xml.encode("utf-8"))

            for elem in root.iter("node"):
                if elem.get("clickable") == "true":
                    bounds = elem.get("bounds", "")
                    # 解析 [x1,y1][x2,y2]
                    import re
                    match = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
                    if match:
                        x1, y1, x2, y2 = map(int, match.groups())
                        elements.append({
                            "text": elem.get("text", ""),
                            "resource_id": elem.get("resource-id", ""),
                            "desc": elem.get("content-desc", ""),
                            "class": elem.get("class", ""),
                            "bounds": (x1, y1, x2, y2),
                            "center": ((x1 + x2) // 2, (y1 + y2) // 2)
                        })
        except Exception as e:
            logger.warning(f"获取可点击元素失败: {e}")

        return elements

    # ==================== 智能操作（融合层）====================

    def smart_click(self, target: str, strategy: str = "auto") -> Tuple[bool, str]:
        """
        智能点击 - 自动选择最优策略

        Args:
            target: 目标描述（文本/id/desc）
            strategy: 策略 - auto/text/id/desc/xpath/ai

        Returns:
            (是否成功, 使用的策略)
        """
        # 策略1: uiautomator2 文本匹配
        if strategy in ("auto", "text"):
            if self.click_by_text(target):
                return True, "u2_text"

        # 策略2: uiautomator2 id 匹配
        if strategy in ("auto", "id"):
            if self.click_by_id(target):
                return True, "u2_id"

        # 策略3: uiautomator2 desc 匹配
        if strategy in ("auto", "desc"):
            if self.click_by_desc(target):
                return True, "u2_desc"

        # 策略4: 需要 AI 介入
        self.stats["ai_fallback"] += 1
        return False, "ai"

    def smart_input(self, text: str, hint: Optional[str] = None) -> Tuple[bool, str]:
        """
        智能输入
        优先找到对应输入框，失败则让 AI 处理
        """
        if hint and self._u2_available():
            # 尝试通过 hint/text 找到输入框并点击
            try:
                elem = self._u2(text=hint)
                if elem.exists:
                    elem.click()
                    time.sleep(0.5)
                    self.input_text(text)
                    return True, "u2_hint"
            except:
                pass

        # 尝试直接输入到焦点元素
        if self.input_text(text):
            return True, "u2_focused"

        return False, "ai"

    # ==================== 统计信息 ====================

    def get_stats(self) -> Dict[str, int]:
        """获取执行统计"""
        return self.stats.copy()

    def print_stats(self):
        """打印统计信息"""
        total = sum(self.stats.values())
        if total == 0:
            return

        logger.info("=" * 50)
        logger.info("执行统计:")
        logger.info(f"  uiautomator2 成功: {self.stats['u2_success']} ({self.stats['u2_success']/max(total,1)*100:.1f}%)")
        logger.info(f"  uiautomator2 失败: {self.stats['u2_fail']}")
        logger.info(f"  AI 视觉回退: {self.stats['ai_fallback']}")
        logger.info(f"  adb 回退: {self.stats['adb_fallback']}")
        logger.info("=" * 50)
