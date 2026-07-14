"""
增强版测试报告生成器
支持 HTML / JSON / Allure / Excel 多种格式
"""
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

from ..utils import logger


class TestReportGenerator:
    """测试报告生成器"""

    def __init__(self, output_dir: str = "reports"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.start_time = datetime.now()
        self.results: List[Dict[str, Any]] = []

    def add_result(self, case_id: str, case_name: str, success: bool,
                   steps: List[Dict] = None, error: str = "", 
                   duration: float = 0, tags: List[str] = None,
                   module: str = "", priority: str = ""):
        """添加测试结果"""
        self.results.append({
            "case_id": case_id,
            "case_name": case_name,
            "success": success,
            "steps": steps or [],
            "error": error,
            "duration": duration,
            "tags": tags or [],
            "module": module,
            "priority": priority,
            "timestamp": datetime.now().isoformat()
        })

    def generate_html(self, filepath: Optional[str] = None) -> str:
        """生成 HTML 报告"""
        if not filepath:
            filepath = self.output_dir / f"report_{self.start_time.strftime('%Y%m%d_%H%M%S')}.html"

        total = len(self.results)
        passed = sum(1 for r in self.results if r["success"])
        failed = total - passed
        duration = sum(r["duration"] for r in self.results)
        pass_rate = passed / max(total, 1) * 100

        # 按模块统计
        module_stats = {}
        for r in self.results:
            mod = r.get("module", "Default")
            if mod not in module_stats:
                module_stats[mod] = {"total": 0, "passed": 0, "failed": 0}
            module_stats[mod]["total"] += 1
            if r["success"]:
                module_stats[mod]["passed"] += 1
            else:
                module_stats[mod]["failed"] += 1

        # 构建模块统计表格行
        module_rows = ""
        for mod, stat in module_stats.items():
            mod_rate = stat["passed"] / max(stat["total"], 1) * 100
            module_rows += f"""
                <tr>
                    <td><strong>{mod}</strong></td>
                    <td>{stat['total']}</td>
                    <td><span class='badge badge-pass'>{stat['passed']}</span></td>
                    <td><span class='badge badge-fail'>{stat['failed']}</span></td>
                    <td>{mod_rate:.1f}%</td>
                </tr>
            """

        # 构建用例详情
        case_items = ""
        for i, r in enumerate(self.results):
            status_class = "pass" if r["success"] else "fail"
            status_icon = "&#10003;" if r["success"] else "&#10007;"
            priority = r.get("priority", "P1")
            priority_class = f"badge-{priority.lower()}"

            # 步骤详情
            steps_html = ""
            if r.get("steps"):
                steps_html = '<div class="step-list">'
                for step in r["steps"]:
                    step_no = step.get("step_no", "?")
                    action = step.get("action", "")
                    target = step.get("target", "")
                    expected = step.get("expected", "")
                    expected_html = f'<div class="step-expected">预期: {expected}</div>' if expected else ""
                    steps_html += f"""
                    <div class="step-item">
                        <div class="step-number">{step_no}</div>
                        <div class="step-content">
                            <div class="step-action">{action}</div>
                            <div class="step-target">{target}</div>
                            {expected_html}
                        </div>
                    </div>
                    """
                steps_html += '</div>'

            # 错误信息
            error_html = ""
            if r.get("error"):
                error_html = f'<div class="error-box">{r["error"]}</div>'

            tags_str = ", ".join(r.get("tags", [])) or "-"

            case_items += f"""
            <div class="case-item {status_class}">
                <div class="case-header" onclick="toggleDetails(this)">
                    <div class="case-status {status_class}">{status_icon}</div>
                    <div class="case-title">[{r['case_id']}] {r['case_name']}</div>
                    <div><span class="badge {priority_class}">{priority}</span></div>
                    <div class="case-meta">{r.get('module', '')}</div>
                    <div class="case-duration">{r['duration']:.1f}s</div>
                </div>
                <div class="case-details">
                    <div><strong>标签:</strong> {tags_str}</div>
                    {steps_html}
                    {error_html}
                </div>
            </div>
            """

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Android AI 测试报告</title>
    <style>
{self._get_css_content()}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>&#129302; Android AI 视觉测试报告</h1>
            <div class="meta">
                生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 
                执行时长: {duration:.1f}s | 
                框架版本: v3.0
            </div>
        </div>

        <div class="stats-grid">
            <div class="stat-card total">
                <div class="number">{total}</div>
                <div class="label">总用例数</div>
            </div>
            <div class="stat-card pass">
                <div class="number">{passed}</div>
                <div class="label">通过</div>
            </div>
            <div class="stat-card fail">
                <div class="number">{failed}</div>
                <div class="label">失败</div>
            </div>
            <div class="stat-card duration">
                <div class="number">{duration:.1f}s</div>
                <div class="label">总耗时</div>
            </div>
        </div>

        <div class="chart-container">
            <h2>&#128202; 通过率分布</h2>
            <div class="progress-bar">
                <div class="progress-pass" style="width: {pass_rate:.1f}%">
                    {pass_rate:.1f}%
                </div>
                <div class="progress-fail" style="width: {100-pass_rate:.1f}%">
                    {100-pass_rate:.1f}%
                </div>
            </div>
        </div>

        <div class="chart-container">
            <h2>&#128194; 模块统计</h2>
            <table class="module-table">
                <tr>
                    <th>模块</th>
                    <th>用例数</th>
                    <th>通过</th>
                    <th>失败</th>
                    <th>通过率</th>
                </tr>
                {module_rows}
            </table>
        </div>

        <div class="cases-container">
            <h2>&#128221; 用例详情</h2>
            <div class="filter-bar">
                <button class="filter-btn active" onclick="filterCases('all')">全部</button>
                <button class="filter-btn" onclick="filterCases('pass')">通过</button>
                <button class="filter-btn" onclick="filterCases('fail')">失败</button>
            </div>

            {case_items}
        </div>

        <div class="footer">
            Generated by Android AI Test Framework v3.0 | Powered by Kimi/OpenAI/Doubao/Qwen/Wenxin
        </div>
    </div>

    <script>
        function toggleDetails(header) {{
            const details = header.nextElementSibling;
            details.classList.toggle('active');
        }}

        function filterCases(type) {{
            document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
            event.target.classList.add('active');

            document.querySelectorAll('.case-item').forEach(item => {{
                if (type === 'all') {{
                    item.style.display = 'block';
                }} else {{
                    item.style.display = item.classList.contains(type) ? 'block' : 'none';
                }}
            }});
        }}
    </script>
</body>
</html>"""

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)

        logger.info(f"HTML 报告已生成: {filepath}")
        return str(filepath)

    def _get_css_content(self) -> str:
        """获取 CSS 样式"""
        css_file = Path(__file__).parent.parent.parent / "reports" / "report_style.css"
        if css_file.exists():
            return css_file.read_text()
        return """
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: Arial, sans-serif; background: #f5f7fa; color: #333; }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        .header { background: linear-gradient(135deg, #667eea, #764ba2); color: white; padding: 30px; border-radius: 12px; margin-bottom: 24px; }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 24px; }
        .stat-card { background: white; padding: 24px; border-radius: 12px; text-align: center; }
        .stat-card .number { font-size: 36px; font-weight: bold; }
        .progress-bar { height: 30px; background: #f0f0f0; border-radius: 15px; overflow: hidden; display: flex; }
        .progress-pass { background: #52c41a; height: 100%; display: flex; align-items: center; justify-content: center; color: white; }
        .progress-fail { background: #f5222d; height: 100%; display: flex; align-items: center; justify-content: center; color: white; }
        .case-item { border: 1px solid #f0f0f0; border-radius: 8px; margin-bottom: 12px; }
        .case-header { padding: 16px; cursor: pointer; display: flex; align-items: center; gap: 12px; background: #fafafa; }
        .case-item.pass .case-header { background: #f6ffed; border-left: 4px solid #52c41a; }
        .case-item.fail .case-header { background: #fff1f0; border-left: 4px solid #f5222d; }
        .case-details { padding: 16px; display: none; }
        .case-details.active { display: block; }
        .error-box { background: #fff1f0; border: 1px solid #ffa39e; border-radius: 6px; padding: 12px; color: #cf1322; }
        """

    def generate_json(self, filepath: Optional[str] = None) -> str:
        """生成 JSON 报告"""
        if not filepath:
            filepath = self.output_dir / f"report_{self.start_time.strftime('%Y%m%d_%H%M%S')}.json"

        total = len(self.results)
        passed = sum(1 for r in self.results if r["success"])

        report = {
            "summary": {
                "total": total,
                "passed": passed,
                "failed": total - passed,
                "pass_rate": f"{passed/max(total,1)*100:.1f}%",
                "duration": sum(r["duration"] for r in self.results),
                "start_time": self.start_time.isoformat(),
                "end_time": datetime.now().isoformat()
            },
            "results": self.results
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        logger.info(f"JSON 报告已生成: {filepath}")
        return str(filepath)

    def generate_allure_results(self, output_dir: Optional[str] = None) -> str:
        """生成 Allure 结果文件"""
        if not output_dir:
            output_dir = self.output_dir / "allure-results"

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        for r in self.results:
            result = {
                "uuid": f"{r['case_id']}_{r['timestamp']}",
                "historyId": r["case_id"],
                "testCaseId": r["case_id"],
                "fullName": f"{r.get('module', 'Default')}.{r['case_name']}",
                "name": r["case_name"],
                "status": "passed" if r["success"] else "failed",
                "stage": "finished",
                "steps": [
                    {
                        "name": f"{s.get('action', '')}: {s.get('target', '')}",
                        "status": "passed" if s.get("success", True) else "failed",
                        "stage": "finished",
                        "parameters": [{"name": k, "value": str(v)} for k, v in s.get("params", {}).items()]
                    }
                    for s in r.get("steps", [])
                ],
                "labels": [
                    {"name": "suite", "value": r.get("module", "Default")},
                    {"name": "severity", "value": r.get("priority", "normal").lower()},
                ] + [{"name": "tag", "value": tag} for tag in r.get("tags", [])],
                "parameters": [],
                "start": int(datetime.fromisoformat(r["timestamp"]).timestamp() * 1000),
                "stop": int(datetime.fromisoformat(r["timestamp"]).timestamp() * 1000 + r.get("duration", 0) * 1000),
            }

            if not r["success"]:
                result["statusDetails"] = {"message": r.get("error", "")}

            filename = f"{r['case_id']}-result.json"
            with open(output_dir / filename, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False)

        logger.info(f"Allure 结果已生成: {output_dir}")
        return str(output_dir)

    def generate_excel(self, filepath: Optional[str] = None) -> str:
        """生成 Excel 报告"""
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        except ImportError:
            logger.warning("生成 Excel 报告需要 openpyxl: pip install openpyxl")
            return ""

        if not filepath:
            filepath = self.output_dir / f"report_{self.start_time.strftime('%Y%m%d_%H%M%S')}.xlsx"

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "测试结果"

        # 样式
        header_font = Font(bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        pass_fill = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
        fail_fill = PatternFill(start_color="F8D7DA", end_color="F8D7DA", fill_type="solid")
        border = Border(
            left=Side(style="thin"), right=Side(style="thin"),
            top=Side(style="thin"), bottom=Side(style="thin")
        )

        # 表头
        headers = ["用例编号", "用例名称", "模块", "优先级", "结果", "耗时(s)", "错误信息", "标签"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border

        # 数据
        for row_idx, r in enumerate(self.results, 2):
            ws.cell(row=row_idx, column=1, value=r["case_id"]).border = border
            ws.cell(row=row_idx, column=2, value=r["case_name"]).border = border
            ws.cell(row=row_idx, column=3, value=r.get("module", "")).border = border
            ws.cell(row=row_idx, column=4, value=r.get("priority", "")).border = border

            result_cell = ws.cell(row=row_idx, column=5, value="通过" if r["success"] else "失败")
            result_cell.border = border
            result_cell.fill = pass_fill if r["success"] else fail_fill

            ws.cell(row=row_idx, column=6, value=r["duration"]).border = border
            ws.cell(row=row_idx, column=7, value=r.get("error", "")).border = border
            ws.cell(row=row_idx, column=8, value=", ".join(r.get("tags", []))).border = border

        # 调整列宽
        ws.column_dimensions["A"].width = 12
        ws.column_dimensions["B"].width = 30
        ws.column_dimensions["C"].width = 15
        ws.column_dimensions["D"].width = 10
        ws.column_dimensions["E"].width = 10
        ws.column_dimensions["F"].width = 12
        ws.column_dimensions["G"].width = 40
        ws.column_dimensions["H"].width = 20

        wb.save(filepath)
        logger.info(f"Excel 报告已生成: {filepath}")
        return str(filepath)

    def generate_all(self, output_dir: Optional[str] = None) -> Dict[str, str]:
        """生成所有格式的报告"""
        if output_dir:
            self.output_dir = Path(output_dir)
            self.output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = self.start_time.strftime('%Y%m%d_%H%M%S')

        reports = {}
        reports["html"] = self.generate_html(self.output_dir / f"report_{timestamp}.html")
        reports["json"] = self.generate_json(self.output_dir / f"report_{timestamp}.json")
        reports["allure"] = self.generate_allure_results()

        try:
            reports["excel"] = self.generate_excel(self.output_dir / f"report_{timestamp}.xlsx")
        except:
            pass

        return reports
