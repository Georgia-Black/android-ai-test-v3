"""
Excel 测试用例读取器
支持 .xlsx / .xls / .csv 格式
"""
import csv
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any, Optional

from ..utils import logger


@dataclass
class TestStep:
    """测试步骤"""
    step_no: int
    action: str           # 操作类型: ai_action, tap, swipe, input, keyevent, assert, wait
    target: str           # 操作目标/描述
    params: Dict[str, Any] = field(default_factory=dict)  # 额外参数
    expected: str = ""     # 预期结果
    retry: int = 0        # 重试次数
    wait_after: float = 1.0  # 操作后等待时间


@dataclass
class TestCase:
    """测试用例"""
    case_id: str
    case_name: str
    module: str           # 所属模块
    priority: str         # 优先级: P0/P1/P2
    precondition: str = ""  # 前置条件
    steps: List[TestStep] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    enabled: bool = True  # 是否启用


class ExcelTestCaseReader:
    """Excel 测试用例读取器"""

    # 支持的列名映射（支持中英文别名）
    COLUMN_MAPPING = {
        # 用例级别
        "case_id": ["用例编号", "用例ID", "Case ID", "case_id", "ID"],
        "case_name": ["用例名称", "用例标题", "Case Name", "case_name", "Name", "Title"],
        "module": ["模块", "所属模块", "Module", "module"],
        "priority": ["优先级", "Priority", "priority", "Level"],
        "precondition": ["前置条件", "前置", "Precondition", "precondition", "Setup"],
        "tags": ["标签", "Tag", "Tags", "tags"],
        "enabled": ["启用", "是否启用", "Enabled", "enabled", "Status"],

        # 步骤级别
        "step_no": ["步骤编号", "步骤号", "Step No", "step_no", "No"],
        "action": ["操作类型", "操作", "Action", "action", "Type"],
        "target": ["操作目标", "目标", "描述", "Target", "target", "Description"],
        "params": ["参数", "额外参数", "Params", "params", "Parameters"],
        "expected": ["预期结果", "预期", "Expected", "expected", "Result"],
        "retry": ["重试次数", "重试", "Retry", "retry"],
        "wait_after": ["等待时间", "等待", "Wait", "wait_after", "Delay"],
    }

    def __init__(self, file_path: str):
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"测试用例文件不存在: {file_path}")

    def read(self) -> List[TestCase]:
        """读取所有测试用例"""
        suffix = self.file_path.suffix.lower()

        if suffix == ".csv":
            return self._read_csv()
        elif suffix in [".xlsx", ".xls"]:
            return self._read_excel()
        else:
            raise ValueError(f"不支持的文件格式: {suffix}，请使用 .xlsx / .xls / .csv")

    def _read_excel(self) -> List[TestCase]:
        """读取 Excel 文件"""
        try:
            import openpyxl
        except ImportError:
            raise ImportError("读取 Excel 需要安装 openpyxl: pip install openpyxl")

        wb = openpyxl.load_workbook(self.file_path, data_only=True)

        # 第一个 sheet 是用例列表，后续 sheet 是步骤详情
        case_sheet = wb.worksheets[0]
        cases = self._parse_case_sheet(case_sheet)

        # 如果有步骤 sheet，读取步骤
        if len(wb.worksheets) > 1:
            step_sheet = wb.worksheets[1]
            steps = self._parse_step_sheet(step_sheet)
            # 将步骤关联到用例
            self._associate_steps(cases, steps)

        return cases

    def _read_csv(self) -> List[TestCase]:
        """读取 CSV 文件"""
        with open(self.file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        # 判断是用例列表还是步骤列表
        if self._detect_sheet_type(rows) == "cases":
            return self._parse_case_rows(rows)
        else:
            # 如果是步骤列表，创建单个用例包含所有步骤
            steps = self._parse_step_rows(rows)
            return [TestCase(
                case_id="CSV_001",
                case_name="CSV导入用例",
                module="Default",
                priority="P1",
                steps=steps
            )]

    def _detect_sheet_type(self, rows: List[Dict]) -> str:
        """检测 sheet 类型: cases 或 steps"""
        if not rows:
            return "cases"

        headers = list(rows[0].keys())
        # 如果有 case_id 列但没有 step_no 列，是用例列表
        has_case_id = any(self._match_column(h, "case_id") for h in headers)
        has_step_no = any(self._match_column(h, "step_no") for h in headers)

        if has_case_id and not has_step_no:
            return "cases"
        return "steps"

    def _match_column(self, header: str, field_name: str) -> bool:
        """匹配列名"""
        header_lower = header.strip().lower()
        aliases = [a.lower() for a in self.COLUMN_MAPPING.get(field_name, [])]
        return header_lower in aliases

    def _get_column_value(self, row: Dict, field_name: str, default: Any = "") -> Any:
        """从行中获取指定字段的值"""
        for key in row.keys():
            if self._match_column(key, field_name):
                value = row[key]
                if value is None:
                    return default
                return value
        return default

    def _parse_case_sheet(self, sheet) -> List[TestCase]:
        """解析用例 sheet"""
        # 获取表头
        headers = [cell.value for cell in sheet[1]]

        cases = []
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:  # 跳过空行
                continue

            row_dict = {headers[i]: val for i, val in enumerate(row) if i < len(headers)}
            case = self._parse_case_row(row_dict)
            if case:
                cases.append(case)

        return cases

    def _parse_case_rows(self, rows: List[Dict]) -> List[TestCase]:
        """解析用例行"""
        cases = []
        for row in rows:
            case = self._parse_case_row(row)
            if case:
                cases.append(case)
        return cases

    def _parse_case_row(self, row: Dict) -> Optional[TestCase]:
        """解析单行用例"""
        case_id = str(self._get_column_value(row, "case_id", "")).strip()
        if not case_id:
            return None

        enabled_val = str(self._get_column_value(row, "enabled", "是")).strip().lower()
        enabled = enabled_val in ["是", "yes", "true", "1", "启用", "enabled", "y"]

        tags_str = str(self._get_column_value(row, "tags", "")).strip()
        tags = [t.strip() for t in tags_str.split(",") if t.strip()] if tags_str else []

        return TestCase(
            case_id=case_id,
            case_name=str(self._get_column_value(row, "case_name", case_id)),
            module=str(self._get_column_value(row, "module", "Default")),
            priority=str(self._get_column_value(row, "priority", "P1")),
            precondition=str(self._get_column_value(row, "precondition", "")),
            tags=tags,
            enabled=enabled
        )

    def _parse_step_sheet(self, sheet) -> List[TestStep]:
        """解析步骤 sheet"""
        headers = [cell.value for cell in sheet[1]]

        steps = []
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if not row or not row[0]:
                continue

            row_dict = {headers[i]: val for i, val in enumerate(row) if i < len(headers)}
            step = self._parse_step_row(row_dict)
            if step:
                steps.append(step)

        return steps

    def _parse_step_rows(self, rows: List[Dict]) -> List[TestStep]:
        """解析步骤行"""
        steps = []
        for row in rows:
            step = self._parse_step_row(row)
            if step:
                steps.append(step)
        return steps

    def _parse_step_row(self, row: Dict) -> Optional[TestStep]:
        """解析单行步骤"""
        step_no = self._get_column_value(row, "step_no", 0)
        try:
            step_no = int(step_no)
        except (ValueError, TypeError):
            step_no = 0

        if step_no == 0:
            return None

        action = str(self._get_column_value(row, "action", "ai_action")).strip().lower()
        target = str(self._get_column_value(row, "target", "")).strip()

        # 解析参数
        params_str = str(self._get_column_value(row, "params", "")).strip()
        params = self._parse_params(params_str)

        # 重试次数
        retry = self._get_column_value(row, "retry", 0)
        try:
            retry = int(retry)
        except:
            retry = 0

        # 等待时间
        wait_after = self._get_column_value(row, "wait_after", 1.0)
        try:
            wait_after = float(wait_after)
        except:
            wait_after = 1.0

        return TestStep(
            step_no=step_no,
            action=action,
            target=target,
            params=params,
            expected=str(self._get_column_value(row, "expected", "")),
            retry=retry,
            wait_after=wait_after
        )

    def _parse_params(self, params_str: str) -> Dict[str, Any]:
        """解析参数字符串"""
        if not params_str:
            return {}

        params = {}
        # 支持格式: "key1=value1,key2=value2" 或 JSON
        if params_str.startswith("{"):
            try:
                import json
                return json.loads(params_str)
            except:
                pass

        # 解析 key=value 格式
        for pair in params_str.split(","):
            pair = pair.strip()
            if "=" in pair:
                key, val = pair.split("=", 1)
                key = key.strip()
                val = val.strip()

                # 尝试转换为数字
                try:
                    if "." in val:
                        val = float(val)
                    else:
                        val = int(val)
                except:
                    pass

                params[key] = val

        return params

    def _associate_steps(self, cases: List[TestCase], steps: List[TestStep]):
        """将步骤关联到用例（通过 case_id 前缀匹配）"""
        # 简单实现：将所有步骤分配给第一个用例
        # 高级实现：根据 case_id 前缀匹配
        if cases and steps:
            cases[0].steps = steps


class TestCaseWriter:
    """测试用例写入器（生成 Excel 模板）"""

    @staticmethod
    def create_template(output_path: str, sheet_type: str = "both"):
        """
        创建 Excel 测试用例模板

        Args:
            output_path: 输出文件路径
            sheet_type: "cases" 只用例列表, "steps" 只步骤, "both" 两者都有
        """
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        except ImportError:
            raise ImportError("生成模板需要安装 openpyxl: pip install openpyxl")

        wb = openpyxl.Workbook()

        # 样式
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin")
        )

        if sheet_type in ["cases", "both"]:
            case_sheet = wb.active
            case_sheet.title = "用例列表"

            case_headers = [
                "用例编号", "用例名称", "模块", "优先级", 
                "前置条件", "标签", "是否启用"
            ]

            for col, header in enumerate(case_headers, 1):
                cell = case_sheet.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = border

            # 示例数据
            example_data = [
                ["TC001", "打开设置并查看版本", "系统设置", "P0", "设备已解锁", "系统,设置", "是"],
                ["TC002", "切换WiFi开关", "系统设置", "P1", "设备已连接WiFi", "系统,网络", "是"],
                ["TC003", "下拉通知栏操作", "通知栏", "P1", "", "系统,通知", "是"],
            ]

            for row_idx, row_data in enumerate(example_data, 2):
                for col_idx, value in enumerate(row_data, 1):
                    cell = case_sheet.cell(row=row_idx, column=col_idx, value=value)
                    cell.border = border
                    cell.alignment = Alignment(vertical="center")

            # 调整列宽
            case_sheet.column_dimensions["A"].width = 12
            case_sheet.column_dimensions["B"].width = 25
            case_sheet.column_dimensions["C"].width = 12
            case_sheet.column_dimensions["D"].width = 10
            case_sheet.column_dimensions["E"].width = 30
            case_sheet.column_dimensions["F"].width = 15
            case_sheet.column_dimensions["G"].width = 12

        if sheet_type in ["steps", "both"]:
            step_sheet = wb.create_sheet(title="测试步骤")

            step_headers = [
                "步骤编号", "操作类型", "操作目标/描述", "参数", 
                "预期结果", "重试次数", "等待时间(秒)"
            ]

            for col, header in enumerate(step_headers, 1):
                cell = step_sheet.cell(row=1, column=col, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = border

            # 示例数据
            example_steps = [
                [1, "ai_action", "打开设置应用", "", "设置页面打开", 0, 2],
                [2, "ai_action", "滑动到底部并点击关于手机", "", "进入关于手机页面", 0, 1],
                [3, "assert", "页面上显示Android版本号", "", "版本号可见", 1, 1],
                [4, "keyevent", "KEYCODE_BACK", "", "返回设置页面", 0, 1],
            ]

            for row_idx, row_data in enumerate(example_steps, 2):
                for col_idx, value in enumerate(row_data, 1):
                    cell = step_sheet.cell(row=row_idx, column=col_idx, value=value)
                    cell.border = border
                    cell.alignment = Alignment(vertical="center")

            step_sheet.column_dimensions["A"].width = 10
            step_sheet.column_dimensions["B"].width = 15
            step_sheet.column_dimensions["C"].width = 35
            step_sheet.column_dimensions["D"].width = 20
            step_sheet.column_dimensions["E"].width = 25
            step_sheet.column_dimensions["F"].width = 12
            step_sheet.column_dimensions["G"].width = 15

        wb.save(output_path)
        logger.info(f"测试用例模板已生成: {output_path}")
