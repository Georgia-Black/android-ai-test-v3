"""
基础页面对象类
提供页面级别的抽象封装
"""
from typing import Optional

from midscene_android.agent import AndroidAgent


class BasePage:
    """基础页面类"""

    def __init__(self, agent: AndroidAgent):
        self.agent = agent

    def is_current_page(self) -> bool:
        """判断当前是否在该页面（子类重写）"""
        raise NotImplementedError

    def wait_for_page_load(self, timeout: int = 10):
        """等待页面加载完成"""
        import time
        start = time.time()
        while time.time() - start < timeout:
            if self.is_current_page():
                return True
            time.sleep(1)
        return False
