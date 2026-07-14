"""
系统级测试用例
测试 Android 系统功能、设置、通知栏等
"""
from page_objects.system_pages import SettingsPage, NotificationPage, HomePage


class TestSystemSettings:
    """系统设置测试"""

    def test_open_settings(self, agent):
        """测试打开设置应用"""
        agent.go_home()
        result = agent.ai_action("打开设置应用")
        assert result, "打开设置失败"
        assert agent.ai_assert("当前是设置页面"), "未进入设置页面"

    def test_about_phone(self, agent):
        """测试关于手机页面"""
        agent.go_home()
        agent.ai_action("打开设置应用")
        agent.ai_action("滑动到底部并点击关于手机")

        assert agent.ai_assert("页面显示 Android 版本信息"), "未显示 Android 版本"
        assert agent.ai_assert("页面显示设备名称"), "未显示设备名称"

    def test_wifi_toggle(self, agent):
        """测试 WiFi 开关"""
        agent.go_home()
        agent.ai_action("打开设置应用")
        agent.ai_action("点击 WLAN 或 WiFi 选项")

        # 关闭 WiFi
        agent.ai_action("如果 WiFi 是开启状态，点击开关关闭它")
        assert agent.ai_assert("WiFi 开关显示为关闭状态"), "WiFi 未关闭"

        # 开启 WiFi
        agent.ai_action("点击 WiFi 开关开启")
        assert agent.ai_assert("WiFi 开关显示为开启状态"), "WiFi 未开启"


class TestNotificationBar:
    """通知栏测试"""

    def test_pull_notification(self, agent):
        """测试下拉通知栏"""
        agent.go_home()

        # 下拉通知栏
        width = agent.device.screen_width
        height = agent.device.screen_height
        agent.swipe(width // 2, 50, width // 2, height // 2, 300)

        assert agent.ai_assert("通知栏已展开"), "通知栏未展开"

        # 收起通知栏
        agent.go_back()

    def test_quick_settings(self, agent):
        """测试快捷设置"""
        agent.go_home()

        notification = NotificationPage(agent)
        notification.open()

        # 测试飞行模式
        notification.toggle_airplane_mode()
        assert agent.ai_assert("飞行模式图标高亮/开启"), "飞行模式未开启"

        notification.toggle_airplane_mode()
        assert agent.ai_assert("飞行模式图标未高亮/关闭"), "飞行模式未关闭"

        notification.close()


class TestAppManagement:
    """应用管理测试"""

    def test_app_install_status(self, agent):
        """测试应用安装状态检查"""
        # 检查常见系统应用
        assert agent.device.is_app_installed("com.android.settings"), "设置应用未安装"
        assert agent.device.is_app_installed("com.android.chrome"), "Chrome 未安装"

    def test_app_switching(self, agent):
        """测试应用切换"""
        agent.go_home()
        agent.open_app("com.android.settings")

        assert agent.ai_assert("当前是设置页面"), "设置未打开"

        agent.go_home()
        agent.open_app("com.android.chrome")

        assert agent.ai_assert("当前是 Chrome 浏览器页面"), "Chrome 未打开"

        # 切换回设置
        agent.keyevent("KEYCODE_APP_SWITCH")
        agent.ai_action("点击设置应用的卡片")
        assert agent.ai_assert("当前是设置页面"), "未切换回设置"


class TestSystemNavigation:
    """系统导航测试"""

    def test_back_navigation(self, agent):
        """测试返回键导航"""
        agent.go_home()
        agent.open_app("com.android.settings")
        agent.ai_action("点击关于手机")

        assert agent.ai_assert("当前是关于手机页面"), "未进入关于手机"

        agent.go_back()
        assert agent.ai_assert("当前是设置页面"), "返回后未回到设置"

        agent.go_back()
        assert agent.ai_assert("当前是手机桌面"), "返回后未回到桌面"

    def test_home_button(self, agent):
        """测试 Home 键"""
        agent.open_app("com.android.settings")
        agent.go_home()

        assert agent.ai_assert("当前是手机桌面"), "Home 键未回到桌面"
