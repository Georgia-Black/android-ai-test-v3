"""
应用级测试用例
测试第三方应用、跨 App 操作等
"""
import pytest


class TestCrossAppOperations:
    """跨应用操作测试"""

    def test_share_from_gallery(self, agent):
        """测试从相册分享图片到微信"""
        agent.go_home()

        # 打开相册
        agent.ai_action("打开相册或图库应用")

        # 选择第一张图片
        agent.ai_action("点击第一张图片")

        # 点击分享
        agent.ai_action("点击分享按钮")

        # 选择微信
        agent.ai_action("在分享列表中找到并点击微信")

        # 断言
        assert agent.ai_assert("进入微信发送界面"), "未进入微信发送界面"

    def test_system_permission_dialog(self, agent):
        """测试系统权限弹窗处理"""
        agent.go_home()

        # 打开相机（通常会触发权限请求）
        agent.ai_action("打开相机应用")

        # 处理权限弹窗
        if agent.ai_assert("屏幕上显示权限请求弹窗"):
            agent.ai_action("点击允许或同意按钮")
            assert agent.ai_assert("权限弹窗已消失"), "权限弹窗未处理"


class TestComplexUI:
    """复杂 UI 场景测试"""

    def test_scroll_and_find(self, agent):
        """测试滚动查找元素"""
        agent.go_home()
        agent.open_app("com.android.settings")

        # 滚动查找特定设置项
        result = agent.ai_action("在设置列表中滚动查找并点击开发者选项")

        # 如果未找到，可能需要先开启开发者模式
        if not result:
            agent.go_back()
            agent.ai_action("滑动到底部，点击关于手机")
            agent.ai_action("连续点击版本号 7 次以开启开发者模式")
            agent.go_back()
            agent.go_back()
            agent.ai_action("滚动查找并点击开发者选项")

        assert agent.ai_assert("当前是开发者选项页面"), "未进入开发者选项"

    def test_webview_interaction(self, agent):
        """测试 WebView 交互"""
        agent.go_home()
        agent.open_app("com.android.chrome")

        # 输入网址
        agent.ai_action("点击地址栏")
        agent.ai_action("在地址栏输入 www.baidu.com 并回车")

        # 等待页面加载
        import time
        time.sleep(3)

        assert agent.ai_assert("百度首页已加载"), "百度首页未加载"

        # 在搜索框输入
        agent.ai_action("点击页面上的搜索框")
        agent.input("Android 测试")
        agent.keyevent("KEYCODE_ENTER")

        time.sleep(2)
        assert agent.ai_assert("搜索结果页面显示"), "搜索结果未显示"
