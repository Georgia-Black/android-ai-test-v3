"""
混合模式测试用例示例
展示 uiautomator2 + AI 视觉融合的优势
"""
import time


class TestHybridMode:
    """混合模式测试 - 标准控件用 uiautomator2，复杂场景用 AI"""

    def test_settings_fast_path(self, agent):
        """
        设置页面测试 - 标准控件走 uiautomator2（快）
        预期: 大部分操作通过 uiautomator2 完成，AI 调用极少
        """
        agent.go_home()

        # 方式1: 智能点击 - 自动选择最优策略
        # 如果 "设置" 是标准文本控件，uiautomator2 直接点击（毫秒级）
        # 如果找不到，自动回退到 AI 视觉（秒级）
        agent.click("设置")

        # 验证进入设置
        assert agent.assert_element_exists(text="设置")

        # 方式2: 直接通过 resource-id 点击（最快）
        # agent.click("com.android.settings:id/dashboard_tile")

        # 滚动到底部 - uiautomator2 原生支持
        agent.scroll_down(distance=800)
        agent.scroll_down(distance=800)

        # 点击 "关于手机" - 智能路由
        agent.click("关于手机")

        # 断言 - 优先 uiautomator2 检查元素存在
        assert agent.assert_element_exists(text="Android 版本")

        # 返回
        agent.go_back()
        agent.go_back()

    def test_wifi_toggle_hybrid(self, agent):
        """
        WiFi 切换测试 - 混合策略
        """
        agent.go_home()
        agent.open_app("com.android.settings")

        # 快速点击 WLAN（uiautomator2）
        agent.click("WLAN")

        # 获取 WiFi 开关状态 - uiautomator2
        if agent.device._u2_available():
            switch = agent.device._u2(className="android.widget.Switch")
            if switch.exists:
                is_checked = switch.info.get("checked", False)
                logger.info(f"WiFi 当前状态: {'开启' if is_checked else '关闭'}")

        # 切换 WiFi - 智能点击
        agent.click("Wi-Fi")  # 或开关文本

        # 复杂断言 - AI 视觉确认图标状态
        assert agent.ai_assert("WiFi 开关状态已改变")

    def test_complex_ui_ai_fallback(self, agent):
        """
        复杂 UI 场景 - 自动回退到 AI
        例如: 游戏界面、地图、图表、自定义 View
        """
        agent.go_home()

        # 打开相机（标准操作）
        agent.open_app("com.android.camera")
        time.sleep(2)

        # 点击拍照按钮 - 可能是自定义 View，uiautomator2 可能找不到
        # 自动回退到 AI 视觉定位
        agent.click("拍照")  # 或 agent.ai_action("点击拍照按钮")

        # 断言照片已拍摄 - AI 视觉
        assert agent.ai_assert("照片已拍摄，显示预览")

    def test_notification_bar(self, agent):
        """
        通知栏操作 - 混合策略
        """
        agent.go_home()

        # 下拉通知栏 - 直接坐标滑动（uiautomator2/adb）
        width = agent.device.screen_width
        height = agent.device.screen_height
        agent.swipe(width // 2, 50, width // 2, height // 2)

        # 点击快捷设置图标 - 智能路由
        # 如果图标有文本描述，uiautomator2 直接点击
        # 否则 AI 视觉识别图标位置
        agent.click("飞行模式")

        # 断言 - AI 视觉确认状态变化
        assert agent.ai_assert("飞行模式图标高亮显示")

        # 关闭飞行模式
        agent.click("飞行模式")

    def test_cross_app_with_cache(self, agent):
        """
        跨应用操作 + AI 坐标缓存
        第二次执行同一操作时，直接使用缓存坐标
        """
        agent.go_home()

        # 第一次: AI 视觉找到 "设置" 坐标并缓存
        result1 = agent.click("设置")

        # 返回桌面
        agent.go_home()

        # 第二次: 直接使用缓存坐标，无需 AI 推理
        result2 = agent.click("设置")

        # 验证缓存命中
        assert len(agent._ai_coord_cache) > 0
        assert "设置" in agent._ai_coord_cache


class TestPerformanceComparison:
    """性能对比测试"""

    def test_uiautomator2_speed(self, agent):
        """测试 uiautomator2 执行速度"""
        agent.go_home()
        agent.open_app("com.android.settings")

        start = time.time()
        # 连续点击多个标准控件
        for _ in range(5):
            agent.device.click_by_text("设置")  # 纯 uiautomator2
        u2_time = time.time() - start

        logger.info(f"uiautomator2 5次点击耗时: {u2_time:.2f}s")
        assert u2_time < 2.0  # 应该非常快

    def test_ai_speed(self, agent):
        """测试 AI 视觉执行速度"""
        agent.go_home()
        agent.open_app("com.android.settings")

        start = time.time()
        # AI 视觉操作
        agent.ai_action("点击设置页面上的搜索图标")
        ai_time = time.time() - start

        logger.info(f"AI 单次操作耗时: {ai_time:.2f}s")
        # AI 需要截图+推理，通常 2-5s
