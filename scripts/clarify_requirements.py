#!/usr/bin/env python3
"""
Requirement Clarification Helper

A lightweight helper script for the requirement-clarification skill.
It can:
1. Generate a Markdown clarification-question template from a rough requirement.
2. Parse A/B/C/D answers or free-text answers from JSON.
3. Render a clarified requirement Markdown file.

This script is intentionally rule-based and dependency-free. The Skill itself should still
use the LLM to customize questions according to the actual requirement context.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class Option:
    key: str
    text: str


@dataclass
class ClarificationQuestion:
    qid: str
    title: str
    question: str
    reason: str
    options: List[Option] = field(default_factory=list)
    default: Optional[str] = None

    def to_markdown(self) -> str:
        lines = [f"### {self.qid}. {self.title}", ""]
        lines.append(f"**问题：** {self.question}")
        lines.append("")
        lines.append(f"**为什么需要澄清：** {self.reason}")
        lines.append("")
        lines.append("**选项：**")
        for opt in self.options:
            default_mark = "（推荐）" if self.default == opt.key else ""
            lines.append(f"- {opt.key}) {opt.text}{default_mark}")
        lines.append("- Z) 其他：我手动说明")
        lines.append("")
        return "\n".join(lines)


def now_str() -> str:
    return _dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def sanitize_title(requirement: str, fallback: str) -> str:
    text = re.sub(r"\s+", " ", requirement.strip())
    text = re.sub(r"[#*_`\[\]<>]", "", text)
    if not text:
        return fallback
    return text[:40] + ("..." if len(text) > 40 else "")


def build_function_questions(requirement: str) -> List[ClarificationQuestion]:
    return [
        ClarificationQuestion(
            qid="Q1",
            title="触发方式",
            question="这个功能在什么情况下被触发？",
            reason="触发方式会影响入口代码、事件监听、接口调用方式和测试触发条件。",
            options=[
                Option("A", "用户主动操作触发，例如点击按钮、提交表单"),
                Option("B", "系统事件触发，例如启动、状态变化、收到通知"),
                Option("C", "定时或周期性触发，例如每天同步、定时清理"),
                Option("D", "由外部接口或其他模块调用触发"),
            ],
            default="A",
        ),
        ClarificationQuestion(
            qid="Q2",
            title="输入数据",
            question="这个功能需要哪些输入数据？这些数据来自哪里？",
            reason="输入字段、类型和来源会影响函数签名、表单字段、接口参数和测试数据构造。",
            options=[
                Option("A", "来自用户输入，需要做必填、格式和长度校验"),
                Option("B", "来自本地数据库或缓存，需要读取已有数据"),
                Option("C", "来自远程接口，需要处理请求失败和超时"),
                Option("D", "不需要外部输入，使用系统当前状态或默认配置"),
            ],
            default="A",
        ),
        ClarificationQuestion(
            qid="Q3",
            title="处理规则",
            question="功能的核心处理规则是什么？如果有多条规则，优先级如何？",
            reason="处理规则决定核心算法、业务判断分支和测试断言。",
            options=[
                Option("A", "按固定规则处理，规则可以直接写死或配置"),
                Option("B", "按用户选择的条件处理，例如筛选、排序、分类"),
                Option("C", "按后端或配置中心返回的规则处理"),
                Option("D", "规则还不确定，需要在需求中标记为待确认"),
            ],
            default="A",
        ),
        ClarificationQuestion(
            qid="Q4",
            title="输出结果",
            question="功能执行成功后应该产生什么结果？",
            reason="输出形式会影响返回值、页面状态、数据库写入、文件生成和验收方式。",
            options=[
                Option("A", "在页面上展示结果或状态提示"),
                Option("B", "返回结构化数据，例如 JSON、列表、对象"),
                Option("C", "写入或更新数据库/本地存储"),
                Option("D", "生成文件、发送通知或触发后续流程"),
            ],
            default="A",
        ),
        ClarificationQuestion(
            qid="Q5",
            title="异常与边界",
            question="出现非法输入、空数据、网络失败或权限不足时，系统应该怎么处理？",
            reason="异常策略会影响错误分支代码、用户提示和负向测试用例。",
            options=[
                Option("A", "阻止继续执行，并给出明确错误提示"),
                Option("B", "使用默认值或空结果继续执行"),
                Option("C", "自动重试，仍失败再提示用户"),
                Option("D", "记录日志但不打断用户流程"),
            ],
            default="A",
        ),
        ClarificationQuestion(
            qid="Q6",
            title="验收标准",
            question="怎样才算这个功能开发完成并通过测试？",
            reason="验收标准会直接决定测试用例、断言和通过/失败判断。",
            options=[
                Option("A", "核心正常流程通过，页面/接口返回符合预期"),
                Option("B", "正常流程 + 主要异常流程都通过"),
                Option("C", "正常、异常、边界、兼容性测试都通过"),
                Option("D", "需要达到明确性能指标，例如响应时间、并发量、成功率"),
            ],
            default="B",
        ),
    ]


def build_project_questions(requirement: str, round_no: int = 1) -> List[ClarificationQuestion]:
    rounds: Dict[int, List[ClarificationQuestion]] = {
        1: [
            ClarificationQuestion(
                "Q1",
                "项目范围",
                "第一版必须包含哪些功能？哪些功能明确不做？",
                "范围会影响模块拆分、开发优先级、测试范围和交付周期。",
                [
                    Option("A", "只做最小可用版本：核心流程 + 必要页面"),
                    Option("B", "做完整业务闭环：用户端 + 管理端 + 数据统计"),
                    Option("C", "分阶段交付：MVP、v1、v2 分别定义范围"),
                    Option("D", "范围暂不确定，需要先列待确认功能清单"),
                ],
                "C",
            ),
            ClarificationQuestion(
                "Q2",
                "目标用户",
                "系统主要给哪些用户使用？是否存在不同角色和权限？",
                "用户角色会影响登录、权限控制、页面可见性和权限测试用例。",
                [
                    Option("A", "只有一种普通用户角色"),
                    Option("B", "普通用户 + 管理员"),
                    Option("C", "多角色，例如用户、商家、运营、审核员、管理员"),
                    Option("D", "允许匿名访问部分功能，登录后解锁完整功能"),
                ],
                "B",
            ),
            ClarificationQuestion(
                "Q3",
                "核心流程",
                "用户完成核心任务的主流程是什么？是否需要取消、重试、回滚？",
                "流程会影响页面跳转、状态机、接口调用顺序和端到端测试。",
                [
                    Option("A", "单向流程：开始 → 提交 → 完成"),
                    Option("B", "支持取消或返回修改"),
                    Option("C", "支持失败重试和状态恢复"),
                    Option("D", "流程较复杂，需要画状态流转或流程图"),
                ],
                "B",
            ),
            ClarificationQuestion(
                "Q4",
                "平台与技术约束",
                "项目运行在哪些平台？是否有指定语言、框架或版本？",
                "平台和技术栈会影响代码结构、API 选择、兼容性和构建方式。",
                [
                    Option("A", "Web 应用"),
                    Option("B", "移动端 App，例如 Android、HarmonyOS、iOS"),
                    Option("C", "后端服务或命令行工具"),
                    Option("D", "多端系统，需要前端、后端、管理端协同"),
                ],
                "A",
            ),
        ],
        2: [
            ClarificationQuestion(
                "Q5",
                "核心数据对象",
                "系统需要管理哪些核心数据对象？每个对象有哪些必要字段？",
                "数据对象决定数据库表、接口字段、表单字段和测试数据。",
                [
                    Option("A", "只有一个核心对象，字段较少"),
                    Option("B", "多个核心对象，存在一对多或多对多关系"),
                    Option("C", "需要文件、图片、附件等非结构化数据"),
                    Option("D", "数据模型暂不确定，需要先列实体清单"),
                ],
                "B",
            ),
            ClarificationQuestion(
                "Q6",
                "数据来源",
                "数据来自用户输入、系统采集、内部数据库还是第三方接口？",
                "数据来源会影响接口设计、授权方式、失败处理和 Mock 测试。",
                [
                    Option("A", "主要由用户手动录入"),
                    Option("B", "主要来自已有数据库"),
                    Option("C", "依赖第三方接口或设备能力"),
                    Option("D", "多种来源组合"),
                ],
                "A",
            ),
            ClarificationQuestion(
                "Q7",
                "业务规则",
                "是否存在排序、筛选、计算、审核、状态流转等业务规则？",
                "业务规则决定核心代码分支和测试覆盖重点。",
                [
                    Option("A", "规则简单，固定写死即可"),
                    Option("B", "规则可配置，需要后台或配置文件"),
                    Option("C", "规则依赖用户角色或状态"),
                    Option("D", "规则尚未确定，需标记待确认"),
                ],
                "A",
            ),
        ],
        3: [
            ClarificationQuestion(
                "Q8",
                "异常处理",
                "系统遇到空数据、网络失败、重复提交、权限不足时如何处理？",
                "异常处理会影响错误分支、用户提示、日志和负向测试。",
                [
                    Option("A", "阻断操作并显示明确错误信息"),
                    Option("B", "自动重试，失败后提示"),
                    Option("C", "允许离线或缓存兜底"),
                    Option("D", "不同异常采用不同策略"),
                ],
                "D",
            ),
            ClarificationQuestion(
                "Q9",
                "非功能需求",
                "是否有性能、安全、隐私、兼容性方面的明确要求？",
                "非功能要求会影响架构、测试指标和上线风险。",
                [
                    Option("A", "暂无特殊要求，按常规实现"),
                    Option("B", "有性能指标，例如响应时间、并发量"),
                    Option("C", "涉及隐私/敏感数据，需要权限、脱敏、加密"),
                    Option("D", "需要兼容特定系统、浏览器或 SDK 版本"),
                ],
                "A",
            ),
            ClarificationQuestion(
                "Q10",
                "验收标准",
                "项目最终如何验收？需要哪些测试用例证明它可用？",
                "验收标准决定测试计划、交付边界和是否可以上线。",
                [
                    Option("A", "核心流程可跑通即可"),
                    Option("B", "核心流程 + 异常流程 + 权限测试"),
                    Option("C", "覆盖功能、接口、数据、权限、性能和兼容性"),
                    Option("D", "需要按正式测试报告或验收清单交付"),
                ],
                "B",
            ),
        ],
    }
    return rounds.get(round_no, rounds[1])


def answer_to_decision(question: ClarificationQuestion, raw: str) -> Dict[str, str]:
    value = str(raw).strip()
    normalized = value.upper().strip()
    option_map = {opt.key.upper(): opt.text for opt in question.options}

    if normalized in {"跳过", "不确定", "以后再说", "待确认", "SKIP"}:
        return {"answer": value, "decision": "待确认", "status": "待确认"}

    if normalized in {"按推荐", "推荐", "你决定", "默认", "DEFAULT"}:
        if question.default and question.default in option_map:
            return {
                "answer": value,
                "decision": option_map[question.default],
                "status": "默认假设",
            }
        return {"answer": value, "decision": "按推荐方案处理", "status": "默认假设"}

    if normalized in option_map:
        return {"answer": normalized, "decision": option_map[normalized], "status": "已确认"}

    # Accept forms like "Q1:A" or "A - xxx".
    match = re.match(r"^(?:Q\d+\s*[:：]\s*)?([A-Z])\b", normalized)
    if match and match.group(1) in option_map:
        key = match.group(1)
        return {"answer": value, "decision": option_map[key], "status": "已确认"}

    return {"answer": value, "decision": value, "status": "已确认"}


def load_answers(path: Path) -> Dict[str, str]:
    if not path.exists():
        raise FileNotFoundError(f"answers file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("answers JSON must be an object, e.g. {\"Q1\": \"A\"}")
    return {str(k).upper(): str(v) for k, v in data.items()}


def render_questions_md(requirement_type: str, requirement: str, round_no: int = 1) -> str:
    title = sanitize_title(requirement, "需求澄清")
    questions = build_function_questions(requirement) if requirement_type == "function" else build_project_questions(requirement, round_no)
    lines = [f"# {title}：澄清问题", "", f"生成时间：{now_str()}", "", "## 原始需求", "", requirement.strip() or "（未提供）", "", "## 澄清问题", ""]
    for q in questions:
        lines.append(q.to_markdown())
    lines.append("## 回答格式示例")
    lines.append("")
    lines.append("```text")
    lines.append("Q1:A")
    lines.append("Q2:我希望支持图片和 PDF，最大 20MB")
    lines.append("Q3:按推荐")
    lines.append("Q4:跳过")
    lines.append("```")
    return "\n".join(lines)


def render_clarified_md(requirement_type: str, requirement: str, answers: Dict[str, str], round_no: int = 1) -> str:
    questions = build_function_questions(requirement) if requirement_type == "function" else build_project_questions(requirement, round_no)
    decisions = []
    for q in questions:
        result = answer_to_decision(q, answers.get(q.qid, "待确认"))
        decisions.append((q, result))

    title = sanitize_title(requirement, "澄清后需求")
    pending = [q.qid for q, r in decisions if r["status"] == "待确认"]
    status = "部分待确认" if pending else "已澄清"

    if requirement_type == "project":
        lines = [
            f"# {title} 需求文档（澄清后）",
            "",
            "## 1. 文档信息",
            f"- 版本：v1.0",
            f"- 生成日期：{now_str()}",
            f"- 需求类型：项目级需求",
            f"- 澄清状态：{status}",
            "",
            "## 2. 原始需求",
            "",
            requirement.strip() or "（未提供）",
            "",
            "## 3. 澄清后的需求概述",
            "",
            "本项目需求已根据用户回答进行结构化澄清。以下内容中的“已确认”表示用户明确选择或手动说明；“默认假设”表示用户授权按推荐方案处理；“待确认”表示仍需在编码前确认。",
            "",
            "## 4. 已确认需求决策",
            "",
            "| 问题编号 | 澄清点 | 最终决策 | 状态 |",
            "|---|---|---|---|",
        ]
        for q, r in decisions:
            lines.append(f"| {q.qid} | {q.title} | {r['decision']} | {r['status']} |")
        lines.extend([
            "",
            "## 5. 功能范围",
            "",
            "根据上述澄清结果拆分项目功能模块。编码前应将每个模块进一步细化为页面、接口、数据对象和测试用例。",
            "",
            "## 6. 用户角色与权限",
            "",
            find_decision(decisions, "目标用户", "待根据澄清结果补充用户角色和权限。"),
            "",
            "## 7. 核心业务流程",
            "",
            find_decision(decisions, "核心流程", "待补充核心流程、失败流程和回退流程。"),
            "",
            "## 8. 数据需求",
            "",
            find_decision(decisions, "核心数据对象", "待补充核心数据对象、字段、来源和状态流转。"),
            "",
            "## 9. 异常与边界处理",
            "",
            find_decision(decisions, "异常处理", "待补充空数据、失败、权限不足、重复提交等处理策略。"),
            "",
            "## 10. 测试与验收标准",
            "",
            find_decision(decisions, "验收标准", "待补充可执行的验收标准和测试用例范围。"),
            "",
            "## 11. 待确认事项",
            "",
        ])
    else:
        lines = [
            f"# {title} 功能需求说明（澄清后）",
            "",
            "## 1. 文档信息",
            f"- 生成日期：{now_str()}",
            f"- 需求类型：功能级需求",
            f"- 澄清状态：{status}",
            "",
            "## 2. 原始需求",
            "",
            requirement.strip() or "（未提供）",
            "",
            "## 3. 澄清后的需求描述",
            "",
            "该功能应按照下列已确认决策实现。默认假设需要在正式开发前由需求方确认；待确认项不应被写死为最终逻辑。",
            "",
            "## 4. 需求决策表",
            "",
            "| 问题编号 | 澄清点 | 用户回答 | 最终决策 | 状态 |",
            "|---|---|---|---|---|",
        ]
        for q, r in decisions:
            lines.append(f"| {q.qid} | {q.title} | {r['answer']} | {r['decision']} | {r['status']} |")
        lines.extend([
            "",
            "## 5. 触发方式",
            "",
            find_decision(decisions, "触发方式", "待确认触发方式。"),
            "",
            "## 6. 输入与数据来源",
            "",
            find_decision(decisions, "输入数据", "待确认输入字段、类型、来源和校验规则。"),
            "",
            "## 7. 处理规则",
            "",
            find_decision(decisions, "处理规则", "待确认核心处理规则。"),
            "",
            "## 8. 输出结果",
            "",
            find_decision(decisions, "输出结果", "待确认输出形式。"),
            "",
            "## 9. 异常与边界处理",
            "",
            find_decision(decisions, "异常与边界", "待确认异常与边界处理。"),
            "",
            "## 10. 验收标准与建议测试用例",
            "",
            find_decision(decisions, "验收标准", "待确认验收标准。"),
            "",
            "建议至少覆盖：正常输入、空输入、非法输入、边界值、重复操作、失败场景。",
            "",
            "## 11. 待确认事项",
            "",
        ])

    if pending:
        for qid in pending:
            q = next(q for q, _ in decisions if q.qid == qid)
            lines.append(f"- {qid}：{q.title} 仍待确认；影响：{q.reason}")
    else:
        lines.append("- 无。")

    lines.extend(["", "## 12. 澄清记录", "", "| 问题编号 | 问题 | 用户回答 | 状态 |", "|---|---|---|---|"])
    for q, r in decisions:
        lines.append(f"| {q.qid} | {q.question} | {r['answer']} | {r['status']} |")

    return "\n".join(lines)


def find_decision(decisions, title: str, fallback: str) -> str:
    for q, r in decisions:
        if q.title == title:
            suffix = ""
            if r["status"] == "默认假设":
                suffix = "（默认假设，建议开发前确认）"
            elif r["status"] == "待确认":
                suffix = "（待确认，不建议直接写死实现）"
            return f"- {r['decision']}{suffix}"
    return f"- {fallback}"


def write_output(content: str, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Requirement clarification helper")
    sub = parser.add_subparsers(dest="command", required=True)

    init_p = sub.add_parser("init", help="Generate clarification questions as Markdown")
    init_p.add_argument("--type", choices=["project", "function"], required=True, help="Requirement type")
    init_p.add_argument("--requirement", required=True, help="Raw requirement text")
    init_p.add_argument("--round", type=int, default=1, help="Project clarification round number")
    init_p.add_argument("--out", required=True, help="Output Markdown path")

    render_p = sub.add_parser("render", help="Render clarified requirement Markdown from answers")
    render_p.add_argument("--type", choices=["project", "function"], required=True, help="Requirement type")
    render_p.add_argument("--requirement", required=True, help="Raw requirement text")
    render_p.add_argument("--answers", required=True, help="Answers JSON path")
    render_p.add_argument("--round", type=int, default=1, help="Project clarification round number")
    render_p.add_argument("--out", required=True, help="Output Markdown path")

    args = parser.parse_args()
    if args.command == "init":
        content = render_questions_md(args.type, args.requirement, args.round)
        write_output(content, Path(args.out))
        print(f"Generated clarification questions: {args.out}")
    elif args.command == "render":
        answers = load_answers(Path(args.answers))
        content = render_clarified_md(args.type, args.requirement, answers, args.round)
        write_output(content, Path(args.out))
        print(f"Generated clarified requirement: {args.out}")


if __name__ == "__main__":
    main()
