"""
模型适配器基类
定义统一的模型调用接口
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class BaseModelAdapter(ABC):
    """多模态视觉模型适配器基类"""

    def __init__(
        self,
        api_key: str,
        api_url: str,
        model: str,
        timeout: int = 60,
        temperature: float = 0.1,
        max_tokens: int = 2048
    ):
        self.api_key = api_key
        self.api_url = api_url
        self.model = model
        self.timeout = timeout
        self.temperature = temperature
        self.max_tokens = max_tokens

    @abstractmethod
    def analyze_ui(self, image_base64: str, instruction: str, screen_width: int, screen_height: int) -> Dict[str, Any]:
        """
        分析 UI 截图并生成操作指令

        Returns:
            {
                "action": "click|swipe|type|scroll|wait|keyevent|assert|done",
                "params": {},
                "reasoning": "模型思考过程"
            }
        """
        pass

    @abstractmethod
    def query_ui(self, image_base64: str, question: str) -> str:
        """查询 UI 信息"""
        pass

    @abstractmethod
    def assert_ui(self, image_base64: str, assertion: str) -> bool:
        """视觉断言"""
        pass

    def _build_system_prompt(self, screen_width: int, screen_height: int) -> str:
        """构建系统提示词"""
        return f"""你是一个 Android UI 自动化测试专家。请分析手机屏幕截图，理解当前界面状态，并根据用户指令生成精确的操作指令。

屏幕分辨率: {screen_width}x{screen_height}

你必须严格按照以下 JSON 格式返回，不要包含任何其他内容：
{{
    "action": "操作类型",
    "params": {{具体参数}},
    "reasoning": "你的思考过程"
}}

操作类型说明:
- click: 点击，params: {{"x": 整数, "y": 整数}}
- long_click: 长按，params: {{"x": 整数, "y": 整数, "duration": 毫秒}}
- swipe: 滑动，params: {{"x1": 整数, "y1": 整数, "x2": 整数, "y2": 整数, "duration": 毫秒}}
- scroll_up/scroll_down: 上下滚动，params: {{"x": 中心x, "y": 中心y, "distance": 距离}}
- type: 输入文本，params: {{"text": "要输入的文本"}}
- keyevent: 按键，params: {{"key": "KEYCODE_BACK|KEYCODE_HOME|KEYCODE_ENTER|KEYCODE_MENU"}}
- wait: 等待，params: {{"seconds": 等待秒数}}
- assert: 断言，params: {{"description": "界面描述", "expected": true/false}}
- done: 任务完成，params: {{}}

重要规则:
1. 坐标必须是相对于屏幕的绝对像素坐标，范围在 0-{screen_width} (x) 和 0-{screen_height} (y) 之间
2. 不要猜测坐标，必须根据图片中元素的实际位置精确计算
3. 如果元素在屏幕外，使用 scroll_up/scroll_down 滚动
4. 每次操作后界面会变化，不要依赖之前的坐标
"""

    def _build_messages(self, image_base64: str, text: str, system_prompt: str) -> list:
        """构建标准消息格式"""
        return [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{image_base64}"}
                    },
                    {"type": "text", "text": text}
                ]
            }
        ]

    def _parse_json_response(self, content: str) -> Dict[str, Any]:
        """解析模型返回的 JSON"""
        import json
        import re

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # 尝试从 markdown 代码块提取
            patterns = [
                r'```(?:json)?\s*(\{.*?\})\s*```',
                r'(\{[\s\S]*?"action"[\s\S]*?\})',
                r'(\{.*\})'
            ]
            for pattern in patterns:
                match = re.search(pattern, content, re.DOTALL)
                if match:
                    try:
                        return json.loads(match.group(1))
                    except:
                        continue
            raise ValueError(f"无法解析模型响应: {content[:200]}")
