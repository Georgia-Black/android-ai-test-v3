"""
pytest 全局配置
支持 AndroidAgent 和 HybridAndroidAgent
"""
import pytest
import os


def pytest_addoption(parser):
    """添加命令行选项"""
    parser.addoption("--device-serial", action="store", default=None, help="设备序列号")
    parser.addoption("--model-provider", action="store", default="kimi",
                     help="模型提供商: kimi/openai/doubao/qwen/wenxin")
    parser.addoption("--model-api-key", action="store", default=None, help="模型 API Key")
    parser.addoption("--model-name", action="store", default=None, help="模型名称")
    parser.addoption("--model-api-url", action="store", default=None, help="自定义 API 地址")
    parser.addoption("--max-steps", action="store", default=20, type=int, help="最大执行步数")
    parser.addoption("--excel-file", action="store", default=None, help="Excel 测试用例文件")
    parser.addoption("--tags", action="store", default=None, help="按标签过滤用例，逗号分隔")
    parser.addoption("--hybrid", action="store_true", default=False, help="使用混合模式（uiautomator2+AI）")
    parser.addoption("--uiauto-priority", action="store_true", default=True,
                     help="优先使用 uiautomator2")


@pytest.fixture(scope="session")
def agent(request):
    """Agent 实例 - 根据参数选择 AndroidAgent 或 HybridAndroidAgent"""
    from midscene_android import AndroidAgent, HybridAndroidAgent

    serial = request.config.getoption("--device-serial")
    provider = request.config.getoption("--model-provider")
    api_key = request.config.getoption("--model-api-key")
    model = request.config.getoption("--model-name")
    api_url = request.config.getoption("--model-api-url")
    max_steps = request.config.getoption("--max-steps")
    use_hybrid = request.config.getoption("--hybrid")
    uiauto_priority = request.config.getoption("--uiauto-priority")

    # 获取 API Key
    if not api_key:
        env_map = {
            "kimi": "KIMI_API_KEY",
            "openai": "OPENAI_API_KEY",
            "doubao": "DOUBAO_API_KEY",
            "qwen": "QWEN_API_KEY",
            "wenxin": "WENXIN_API_KEY"
        }
        env_key = env_map.get(provider, "MODEL_API_KEY")
        api_key = os.getenv(env_key) or os.getenv("MODEL_API_KEY")

    if not api_key:
        pytest.skip(f"未设置 {provider} 的 API Key")

    # 选择 Agent 类型
    if use_hybrid:
        agent = HybridAndroidAgent(
            device_serial=serial,
            model_provider=provider,
            model_api_key=api_key,
            model_name=model,
            model_api_url=api_url,
            uiauto_priority=uiauto_priority,
            max_steps=max_steps
        )
    else:
        agent = AndroidAgent(
            device_serial=serial,
            model_provider=provider,
            model_api_key=api_key,
            model_name=model,
            model_api_url=api_url,
            max_steps=max_steps
        )

    yield agent

    # 测试结束清理
    if hasattr(agent, 'print_stats'):
        agent.print_stats()
    agent.go_home()


@pytest.fixture(autouse=True)
def reset_to_home(agent):
    """每个测试用例结束后回到桌面"""
    yield
    agent.go_home()
    if hasattr(agent, 'clear_history'):
        agent.clear_history()
