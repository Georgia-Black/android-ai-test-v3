#!/usr/bin/env python3
"""
Excel 测试用例执行入口 - 自动生成多格式报告
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from midscene_android import AndroidAgent, HybridAndroidAgent
from midscene_android.data_driver import ExcelTestCaseReader, ExcelTestExecutor, TestCaseWriter


def main():
    parser = argparse.ArgumentParser(description="Android AI 视觉测试 - Excel 数据驱动")
    parser.add_argument("--excel", "-e", required=True, help="Excel/CSV 测试用例文件")
    parser.add_argument("--provider", "-p", default="kimi", 
                        help="模型提供商: kimi/openai/doubao/qwen/wenxin")
    parser.add_argument("--api-key", "-k", default=None, help="API Key")
    parser.add_argument("--model", "-m", default=None, help="模型名称")
    parser.add_argument("--url", "-u", default=None, help="自定义 API 地址")
    parser.add_argument("--device", "-d", default=None, help="设备序列号")
    parser.add_argument("--tags", "-t", default=None, help="按标签过滤，逗号分隔")
    parser.add_argument("--report-dir", "-r", default="reports", help="报告输出目录")
    parser.add_argument("--hybrid", action="store_true", help="使用混合模式")
    parser.add_argument("--create-template", action="store_true", help="生成 Excel 模板")

    args = parser.parse_args()

    # 生成模板
    if args.create_template:
        TestCaseWriter.create_template(args.excel)
        print(f"模板已生成: {args.excel}")
        return

    # 获取 API Key
    api_key = args.api_key
    if not api_key:
        env_map = {
            "kimi": "KIMI_API_KEY",
            "openai": "OPENAI_API_KEY",
            "doubao": "DOUBAO_API_KEY",
            "qwen": "QWEN_API_KEY",
            "wenxin": "WENXIN_API_KEY"
        }
        env_key = env_map.get(args.provider, "MODEL_API_KEY")
        api_key = os.getenv(env_key) or os.getenv("MODEL_API_KEY")

    if not api_key:
        print(f"错误: 未提供 {args.provider} 的 API Key")
        sys.exit(1)

    # 初始化 Agent
    print(f"初始化 Agent [模型: {args.provider}]...")
    AgentClass = HybridAndroidAgent if args.hybrid else AndroidAgent
    agent = AgentClass(
        device_serial=args.device,
        model_provider=args.provider,
        model_api_key=api_key,
        model_name=args.model,
        model_api_url=args.url
    )

    # 读取测试用例
    print(f"读取测试用例: {args.excel}")
    reader = ExcelTestCaseReader(args.excel)
    cases = reader.read()
    print(f"共读取 {len(cases)} 条用例")

    # 标签过滤
    filter_tags = None
    if args.tags:
        filter_tags = [t.strip() for t in args.tags.split(",")]
        print(f"按标签过滤: {filter_tags}")

    # 执行测试
    print("\n开始执行测试...")
    executor = ExcelTestExecutor(agent)
    summary = executor.execute_cases(cases, filter_tags=filter_tags)

    # 生成报告
    print("\n生成测试报告...")
    reports = executor.generate_reports(args.report_dir)

    print(f"\n{'='*60}")
    print(f"测试执行完成!")
    print(f"总计: {summary['total']}")
    print(f"通过: {summary['passed']}")
    print(f"失败: {summary['failed']}")
    print(f"跳过: {summary['skipped']}")
    print(f"通过率: {summary['pass_rate']}")
    print(f"\n报告文件:")
    for fmt, path in reports.items():
        print(f"  [{fmt.upper()}] {path}")

    sys.exit(0 if summary['failed'] == 0 else 1)


if __name__ == "__main__":
    main()
