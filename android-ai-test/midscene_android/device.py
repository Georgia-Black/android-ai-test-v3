"""
Android 设备控制 - 基于 adb
"""
import subprocess
import time
from typing import Optional, Tuple

from .utils import logger


class AndroidDevice:
    """Android 设备控制器"""

    def __init__(self, serial: Optional[str] = None):
        self.serial = serial
        self._check_adb()
        self.screen_width, self.screen_height = self.get_screen_size()
        logger.info(f"设备初始化完成: {self.serial or 'default'}, 分辨率: {self.screen_width}x{self.screen_height}")

    def _adb_cmd(self, args: list) -> str:
        """执行 adb 命令"""
        cmd = ["adb"]
        if self.serial:
            cmd.extend(["-s", self.serial])
        cmd.extend(args)

        try:
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                timeout=30,
                check=True
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            logger.error(f"adb 命令失败: {' '.join(cmd)}, 错误: {e.stderr}")
            raise

    def _check_adb(self):
        """检查 adb 可用性"""
        try:
            subprocess.run(["adb", "version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise RuntimeError("adb 未安装或未添加到 PATH")

    def get_screen_size(self) -> Tuple[int, int]:
        """获取屏幕分辨率"""
        output = self._adb_cmd(["shell", "wm", "size"])
        # 输出格式: Physical size: 1080x2400
        size_str = output.split(":")[-1].strip()
        width, height = map(int, size_str.split("x"))
        return width, height

    def screenshot(self) -> bytes:
        """截图并返回图片 bytes"""
        self._adb_cmd(["shell", "screencap", "-p", "/sdcard/midscene_screenshot.png"])
        self._adb_cmd(["pull", "/sdcard/midscene_screenshot.png", "/tmp/midscene_current.png"])

        with open("/tmp/midscene_current.png", "rb") as f:
            return f.read()

    def tap(self, x: int, y: int):
        """点击坐标"""
        logger.info(f"点击: ({x}, {y})")
        self._adb_cmd(["shell", "input", "tap", str(x), str(y)])

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration: int = 300):
        """滑动"""
        logger.info(f"滑动: ({x1},{y1}) -> ({x2},{y2}), 时长: {duration}ms")
        self._adb_cmd([
            "shell", "input", "swipe",
            str(x1), str(y1), str(x2), str(y2), str(duration)
        ])

    def input_text(self, text: str):
        """输入文本"""
        # 处理特殊字符
        safe_text = text.replace(" ", "%s").replace("&", "\&").replace("(", "\(").replace(")", "\)")
        logger.info(f"输入文本: {text}")
        self._adb_cmd(["shell", "input", "text", safe_text])

    def keyevent(self, keycode: str):
        """发送按键事件"""
        logger.info(f"按键: {keycode}")
        self._adb_cmd(["shell", "input", "keyevent", keycode])

    def go_back(self):
        """返回键"""
        self.keyevent("KEYCODE_BACK")

    def go_home(self):
        """Home 键"""
        self.keyevent("KEYCODE_HOME")

    def open_app(self, package_name: str):
        """打开应用"""
        logger.info(f"打开应用: {package_name}")
        self._adb_cmd(["shell", "am", "start", "-n", f"{package_name}/.MainActivity"])

    def install_app(self, apk_path: str):
        """安装 APK"""
        logger.info(f"安装应用: {apk_path}")
        self._adb_cmd(["install", "-r", apk_path])

    def uninstall_app(self, package_name: str):
        """卸载应用"""
        logger.info(f"卸载应用: {package_name}")
        self._adb_cmd(["uninstall", package_name])

    def is_app_installed(self, package_name: str) -> bool:
        """检查应用是否已安装"""
        try:
            output = self._adb_cmd(["shell", "pm", "list", "packages", package_name])
            return package_name in output
        except:
            return False

    def get_current_package(self) -> str:
        """获取当前前台应用包名"""
        output = self._adb_cmd([
            "shell", "dumpsys", "window", "windows", "|", "grep", "mCurrentFocus"
        ])
        # 解析包名
        if "{" in output:
            parts = output.split("{")[-1].split("}")[0].split("/")
            return parts[0]
        return ""

    def pull_file(self, remote_path: str, local_path: str):
        """从设备拉取文件"""
        self._adb_cmd(["pull", remote_path, local_path])

    def push_file(self, local_path: str, remote_path: str):
        """推送文件到设备"""
        self._adb_cmd(["push", local_path, remote_path])

    def clear_app_data(self, package_name: str):
        """清除应用数据"""
        logger.info(f"清除应用数据: {package_name}")
        self._adb_cmd(["shell", "pm", "clear", package_name])

    def dump_ui_hierarchy(self) -> str:
        """获取 UI 层级（辅助调试）"""
        self._adb_cmd(["shell", "uiautomator", "dump", "/sdcard/window_dump.xml"])
        self._adb_cmd(["pull", "/sdcard/window_dump.xml", "/tmp/window_dump.xml"])
        with open("/tmp/window_dump.xml", "r", encoding="utf-8") as f:
            return f.read()
