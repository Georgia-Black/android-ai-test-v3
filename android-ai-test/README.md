# Android AI 视觉测试框架 v3.0

基于多模态大模型 + uiautomator2 融合的 Android 系统级 UI 自动化测试框架。

## 核心特性

| 特性 | 说明 |
|------|------|
| **5 大模型支持** | Kimi / OpenAI(GPT-4o) / 豆包 / 通义千问 / 文心一言 |
| **uiautomator2 融合** | 标准控件走 uiautomator2（毫秒级），复杂场景回退 AI（秒级） |
| **Excel 数据驱动** | 测试用例通过 Excel/CSV 管理 |
| **AI 坐标缓存** | 首次 AI 定位后缓存坐标，后续直接复用 |
| **系统级测试** | 设置、通知栏、权限弹窗、多 App 切换 |
| **纯 Python** | 无需 Node.js |

## 架构对比

```
纯 AI 模式 (v2.0)              混合模式 (v3.0)
┌─────────────┐                ┌─────────────────┐
│   AI 视觉    │  每次 2-5s     │  uiautomator2   │  每次 50-200ms
│   (截图+推理) │                │  (标准控件)      │
└─────────────┘                └─────────────────┘
                                      ↓ 失败
                               ┌─────────────────┐
                               │   AI 视觉回退    │  仅复杂场景
                               │   (截图+推理)    │
                               └─────────────────┘
```

## 快速开始

### 1. 安装

```bash
pip install -r requirements.txt
# 或单独安装
pip install uiautomator2 requests Pillow openpyxl
```

### 2. 初始化 uiautomator2

```bash
python -m uiautomator2 init
```

### 3. 配置模型

```bash
export KIMI_API_KEY="sk-xxx"
```

### 4. 运行测试

**纯 AI 模式（v2.0 兼容）:**
```bash
pytest test_cases/test_system.py -v
```

**混合模式（推荐，uiautomator2 + AI）:**
```bash
pytest test_cases/test_hybrid.py -v --hybrid

# 关闭 uiautomator2 优先（纯 AI）
pytest test_cases/test_hybrid.py -v --hybrid --uiauto-priority=False
```

**指定模型:**
```bash
pytest test_cases/ --hybrid --model-provider=openai --model-api-key=sk-xxx
```

## 混合 Agent API

```python
from midscene_android import HybridAndroidAgent

agent = HybridAndroidAgent(
    model_provider="kimi",
    uiauto_priority=True  # 优先 uiautomator2
)

# ========== 快速操作（自动路由）==========
# 标准控件 -> uiautomator2 (毫秒级)
agent.click("设置")                    # 通过文本
agent.click("com.app:id/btn")        # 通过 resource-id
agent.click("关于手机")               # 通过 content-desc

# 输入文本
agent.input("13800138000", hint="手机号")

# ========== AI 操作（复杂场景）==========
# 自定义 View / 游戏 / 图表 -> AI 视觉 (秒级)
agent.ai_action("点击右上角的更多菜单")
agent.ai_assert("地图上显示当前位置标记")
agent.ai_query("这个列表有多少项？")

# ========== 直接控制 ==========
agent.tap(500, 800)
agent.swipe(500, 1000, 500, 200)
agent.keyevent("KEYCODE_BACK")
agent.go_home()
agent.open_app("com.android.settings")

# ========== 混合断言 ==========
# 优先 uiautomator2 检查，失败回退 AI
agent.assert_element_exists(text="登录")
agent.assert_element_exists(resource_id="com.app:id/login_btn")

# ========== 统计 ==========
agent.print_stats()
# 输出:
#   uiautomator2 成功: 85 (85.0%)
#   uiautomator2 失败: 5
#   AI 视觉回退: 10
#   缓存坐标数: 8
```

## 模型配置

| 提供商 | 参数 | 环境变量 | 默认模型 |
|--------|------|---------|---------|
| Kimi | `--model-provider=kimi` | `KIMI_API_KEY` | `kimi-latest` |
| OpenAI | `--model-provider=openai` | `OPENAI_API_KEY` | `gpt-4o` |
| 豆包 | `--model-provider=doubao` | `DOUBAO_API_KEY` | `doubao-vision-pro-32k` |
| 千问 | `--model-provider=qwen` | `QWEN_API_KEY` | `qwen-vl-max-latest` |
| 文心 | `--model-provider=wenxin` | `WENXIN_API_KEY` | `ernie-vil-3.0` |

## Excel 用例格式

### Sheet1: 用例列表

| 用例编号 | 用例名称 | 模块 | 优先级 | 前置条件 | 标签 | 是否启用 |
|---------|---------|------|--------|---------|------|---------|
| TC001 | 打开设置 | 系统 | P0 | 设备解锁 | 系统 | 是 |

### Sheet2: 测试步骤

| 步骤编号 | 操作类型 | 操作目标/描述 | 参数 | 预期结果 | 重试次数 | 等待时间 |
|---------|---------|-------------|------|---------|---------|---------|
| 1 | ai_action | 打开设置应用 | | 设置打开 | 0 | 2 |
| 2 | click | 关于手机 | | 进入页面 | 0 | 1 |
| 3 | assert | 显示版本号 | | 版本可见 | 1 | 1 |

**操作类型**: `ai_action` `click` `tap` `swipe` `input` `keyevent` `assert` `query` `wait` `home` `back` `open_app`

## 执行 Excel 测试

```bash
# 生成模板
python run_excel_tests.py --excel test_data/template.xlsx --create-template

# 执行测试
python run_excel_tests.py --excel test_data/test_cases.xlsx --hybrid --provider kimi
```

## 性能对比

| 场景 | 纯 AI 模式 | 混合模式 | 提升 |
|------|-----------|---------|------|
| 标准控件点击 | 2-5s | 50-200ms | **10-100x** |
| 文本输入 | 2-5s | 100-300ms | **10-50x** |
| 元素存在检查 | 2-5s | 100-500ms | **5-50x** |
| 复杂 UI 操作 | 2-5s | 2-5s | 持平 |
| 游戏/Canvas | 2-5s | 2-5s | 持平 |

## 项目结构

```
android-ai-test/
├── midscene_android/
│   ├── hybrid_agent.py       # 混合 Agent（uiautomator2 + AI）
│   ├── hybrid_device.py      # 混合设备控制器
│   ├── agent.py              # 纯 AI Agent
│   ├── device.py             # adb 设备控制
│   ├── vision.py             # 视觉模型接口
│   ├── action.py             # 动作执行
│   ├── model_adapters/       # 多模型适配器
│   │   ├── factory.py
│   │   ├── kimi_adapter.py
│   │   ├── openai_adapter.py
│   │   ├── doubao_adapter.py
│   │   ├── qwen_adapter.py
│   │   └── wenxin_adapter.py
│   └── data_driver/          # Excel 数据驱动
│       ├── excel_reader.py
│       └── test_executor.py
├── page_objects/             # 页面对象
├── test_cases/               # 测试用例
│   ├── test_system.py        # 纯 AI 测试
│   ├── test_hybrid.py      # 混合模式测试
│   └── test_apps.py
├── test_data/                # Excel/CSV 用例
├── config/                   # 配置
├── run_excel_tests.py        # Excel 执行入口
└── README.md
```

## License

MIT
