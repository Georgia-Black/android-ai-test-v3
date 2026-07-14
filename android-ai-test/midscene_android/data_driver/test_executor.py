"""
Excel 测试用例执行器 - 集成报告生成
读取 Excel 用例并调用 Agent 执行，自动生成多格式报告
"""
import time
from typing import List, Dict, Any, Optional

from ..agent import AndroidAgent
from ..hybrid_agent import HybridAndroidAgent
from ..utils import logger
from .excel_reader import TestCase, TestStep
from .report_generator import TestReportGenerator


class ExcelTestExecutor:
    """Excel 测试用例执行器 - 带报告生成"""

    def __init__(self, agent: AndroidAgent):
        self.agent = agent
        self.results: List[Dict[str, Any]] = []
        self.report_generator = TestReportGenerator()

    def execute_cases(self, cases: List[TestCase], filter_tags: Optional[List[str]] = None) -> Dict[str, Any]:
        """批量执行测试用例并生成报告"""
        total = 0
        passed = 0
        failed = 0
        skipped = 0

        for case in cases:
            if not case.enabled:
                logger.info(f"跳过禁用用例: {case.case_id} - {case.case_name}")
                skipped += 1
                continue

            if filter_tags and not any(tag in case.tags for tag in filter_tags):
                continue

            total += 1
            logger.info(f"\n{'='*60}")
            logger.info(f"执行用例: [{case.case_id}] {case.case_name}")
            logger.info(f"模块: {case.module}, 优先级: {case.priority}")

            start_time = time.time()
            try:
                result = self.execute_case(case)
                duration = time.time() - start_time

                # 添加到报告生成器
                self.report_generator.add_result(
                    case_id=case.case_id,
                    case_name=case.case_name,
                    success=result["success"],
                    steps=result.get("steps", []),
                    error=result.get("error", ""),
                    duration=duration,
                    tags=case.tags,
                    module=case.module,
                    priority=case.priority
                )

                if result["success"]:
                    passed += 1
                    logger.info(f"用例通过: {case.case_id}")
                else:
                    failed += 1
                    logger.error(f"用例失败: {case.case_id} - {result.get('error', 'Unknown')}")
            except Exception as e:
                duration = time.time() - start_time
                failed += 1
                logger.error(f"用例异常: {case.case_id} - {e}")

                self.report_generator.add_result(
                    case_id=case.case_id,
                    case_name=case.case_name,
                    success=False,
                    error=str(e),
                    duration=duration,
                    tags=case.tags,
                    module=case.module,
                    priority=case.priority
                )

        summary = {
            "total": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "pass_rate": f"{passed/max(total,1)*100:.1f}%"
        }

        logger.info(f"\n{'='*60}")
        logger.info(f"测试执行完成: 总计={total}, 通过={passed}, 失败={failed}, 跳过={skipped}")
        logger.info(f"通过率: {summary['pass_rate']}")

        return summary

    def execute_case(self, case: TestCase) -> Dict[str, Any]:
        """执行单个测试用例"""
        step_results = []

        if case.precondition:
            logger.info(f"前置条件: {case.precondition}")
            self.agent.go_home()
            time.sleep(1)

        for step in sorted(case.steps, key=lambda s: s.step_no):
            logger.info(f"--- 步骤 {step.step_no}: {step.action} -> {step.target} ---")

            step_result = self._execute_step(step)
            step_results.append(step_result)

            if not step_result["success"]:
                if step.retry > 0:
                    logger.info(f"步骤失败，开始重试 (最多{step.retry}次)")
                    for retry_count in range(step.retry):
                        time.sleep(2)
                        logger.info(f"第 {retry_count + 1} 次重试...")
                        step_result = self._execute_step(step)
                        if step_result["success"]:
                            break
                    step_results[-1] = step_result

                if not step_result["success"]:
                    return {
                        "case_id": case.case_id,
                        "case_name": case.case_name,
                        "success": False,
                        "steps": step_results,
                        "error": f"步骤 {step.step_no} 失败: {step_result.get('error', '')}"
                    }

            if step.wait_after > 0:
                time.sleep(step.wait_after)

        return {
            "case_id": case.case_id,
            "case_name": case.case_name,
            "success": True,
            "steps": step_results
        }

    def _execute_step(self, step: TestStep) -> Dict[str, Any]:
        """执行单个步骤"""
        result = {
            "step_no": step.step_no,
            "action": step.action,
            "target": step.target,
            "success": False,
            "error": ""
        }

        try:
            if step.action == "ai_action":
                success = self.agent.ai_action(step.target)
                result["success"] = success

            elif step.action == "click":
                if hasattr(self.agent, 'click'):
                    result["success"] = self.agent.click(step.target)
                else:
                    result["success"] = self.agent.ai_action(f"点击 '{step.target}'")

            elif step.action == "tap":
                x = int(step.params.get("x", 0))
                y = int(step.params.get("y", 0))
                self.agent.tap(x, y)
                result["success"] = True

            elif step.action == "swipe":
                x1 = int(step.params.get("x1", 0))
                y1 = int(step.params.get("y1", 0))
                x2 = int(step.params.get("x2", 0))
                y2 = int(step.params.get("y2", 0))
                duration = int(step.params.get("duration", 300))
                self.agent.swipe(x1, y1, x2, y2, duration)
                result["success"] = True

            elif step.action == "input":
                text = step.target
                if hasattr(self.agent, 'input'):
                    result["success"] = self.agent.input(text)
                else:
                    self.agent.input_text(text)
                    result["success"] = True

            elif step.action == "keyevent":
                key = step.target
                self.agent.keyevent(key)
                result["success"] = True

            elif step.action == "assert":
                if hasattr(self.agent, 'assert_element_exists'):
                    result["success"] = self.agent.assert_element_exists(text=step.target)
                else:
                    result["success"] = self.agent.ai_assert(step.target, retry=step.retry)

            elif step.action == "query":
                answer = self.agent.ai_query(step.target)
                result["success"] = True
                result["answer"] = answer

            elif step.action == "wait":
                seconds = float(step.params.get("seconds", 1))
                time.sleep(seconds)
                result["success"] = True

            elif step.action == "home":
                self.agent.go_home()
                result["success"] = True

            elif step.action == "back":
                self.agent.go_back()
                result["success"] = True

            elif step.action == "open_app":
                package = step.target
                self.agent.open_app(package)
                result["success"] = True

            else:
                result["error"] = f"未知操作类型: {step.action}"

        except Exception as e:
            result["error"] = str(e)
            logger.error(f"步骤 {step.step_no} 执行异常: {e}")

        return result

    def generate_reports(self, output_dir: str = "reports") -> Dict[str, str]:
        """生成所有格式的报告"""
        return self.report_generator.generate_all(output_dir)

    def get_results(self) -> List[Dict[str, Any]]:
        """获取所有执行结果"""
        return self.results
