"""
系统页面封装
"""
from .base_page import BasePage


class SettingsPage(BasePage):
    """设置页面"""

    def is_current_page(self) -> bool:
        return self.agent.ai_assert("当前是设置页面")

    def open_about_phone(self):
        """打开关于手机"""
        self.agent.ai_action("滑动到底部并点击关于手机")

    def open_wifi_settings(self):
        """打开 WiFi 设置"""
        self.agent.ai_action("点击 WLAN 或 WiFi 选项")

    def toggle_wifi(self, enable: bool = True):
        """切换 WiFi 开关"""
        action = "开启" if enable else "关闭"
        self.agent.ai_action(f"点击 WiFi 开关将其{action}")

    def get_android_version(self) -> str:
        """获取 Android 版本"""
        self.open_about_phone()
        return self.agent.ai_query("Android 版本号是多少？只返回版本号")


class NotificationPage(BasePage):
    """通知栏/快捷设置"""

    def open(self):
        """下拉通知栏"""
        # 从屏幕顶部下滑
        width = self.agent.device.screen_width
        height = self.agent.device.screen_height
        self.agent.swipe(width // 2, 50, width // 2, height // 2, 300)

    def close(self):
        """收起通知栏"""
        self.agent.go_back()

    def toggle_airplane_mode(self):
        """切换飞行模式"""
        self.agent.ai_action("点击飞行模式图标")

    def toggle_bluetooth(self):
        """切换蓝牙"""
        self.agent.ai_action("点击蓝牙图标")

    def toggle_flashlight(self):
        """切换手电筒"""
        self.agent.ai_action("点击手电筒图标")


class HomePage(BasePage):
    """桌面首页"""

    def is_current_page(self) -> bool:
        return self.agent.ai_assert("当前是手机桌面/主屏幕")

    def open_app_by_name(self, app_name: str):
        """通过应用名称打开应用"""
        self.agent.ai_action(f"在桌面上找到并点击 {app_name} 应用图标")

    def swipe_to_page(self, direction: str = "right"):
        """滑动到相邻页面"""
        width = self.agent.device.screen_width
        height = self.agent.device.screen_height
        if direction == "right":
            self.agent.swipe(width * 0.8, height // 2, width * 0.2, height // 2, 300)
        else:
            self.agent.swipe(width * 0.2, height // 2, width * 0.8, height // 2, 300)
