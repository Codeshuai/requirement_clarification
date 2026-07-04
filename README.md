# 需求澄清助手 | Requirement Clarification Skill

一个面向软件开发场景的 Claude Skill，用于处理模糊、不完整或实现路径不清晰的需求。它会先进行需求审查，找出影响代码生成和测试用例生成的关键不确定点，然后一次性生成带 A/B/C/D 选项的澄清问题，最后根据用户回答重写需求并导出 Markdown 文件。

## 适用场景

- 用户只有一句话想法，需要补成可开发需求
- 需求描述过于模糊，无法直接生成代码
- 需要在生成代码前明确输入、输出、异常、验收标准
- 需要同时面向技术用户和低技术用户进行需求澄清
- 需要把澄清后的需求保存为 `.md` 文件，供后续开发或测试使用

## 功能特性

- **项目级 / 功能级双模式**：完整项目输出需求文档，单个功能输出功能需求说明
- **先审查后澄清**：先识别缺口，再生成问题，避免泛泛提问
- **选项式澄清**：每个问题提供 A/B/C/D 选项，并支持用户手动输入
- **项目级多轮澄清**：按范围、数据、异常、验收等主题逐轮推进
- **功能级一轮搞定**：尽量一次性问完所有会影响编码和测试的问题
- **Markdown 交付**：最终生成澄清后的 `.md` 文件
- **辅助脚本**：提供一个 Python CLI 脚本，用于生成问题模板、解析回答、导出澄清结果

## 安装

将 `SKILL.md` 放到对应平台的 Skill 目录：

```bash
# 全局安装
~/.claude/skills/requirement-clarification/SKILL.md

# 项目级安装
your-project/.claude/skills/requirement-clarification/SKILL.md
```

如果需要使用辅助脚本，把整个目录复制到 skill 目录即可：

```bash
~/.claude/skills/requirement-clarification/
├── SKILL.md
├── README.md
└── scripts/
    └── clarify_requirements.py
```

## 使用方式

```bash
# 启动交互式需求澄清
/requirement-clarification

# 直接传入需求描述或文件路径，具体取决于你的 Agent 平台支持方式
/requirement-clarification "帮我做一个课程预约系统"
```

## 工作流

```text
Phase 0 需求类型选择       → 项目级需求 / 功能级需求
Phase 1 需求输入           → 文件、粘贴内容或一句话描述
Phase 2 需求审查           → 找出影响编码和测试的缺口
Phase 3 生成澄清问题       → A/B/C/D 选项 + 手动输入
Phase 4 解析用户回答       → 选项、自由文本、跳过、按推荐
Phase 5 重写并导出 MD      → 项目需求文档 / 功能需求说明
```

## 脚本用法

脚本不是必须的；它用于在本地快速生成澄清问题模板、解析用户回答并导出 Markdown。

```bash
python scripts/clarify_requirements.py init \
  --type function \
  --requirement "实现一个图片上传功能" \
  --out questions.md

python scripts/clarify_requirements.py render \
  --type function \
  --requirement "实现一个图片上传功能" \
  --answers answers.json \
  --out clarified_function_requirement.md
```

示例 `answers.json`：

```json
{
  "Q1": "A",
  "Q2": "图片和 PDF，最大 20MB",
  "Q3": "B",
  "Q4": "按推荐"
}
```

## 输出文件

- 项目级需求：`clarified_project_requirements.md`
- 功能级需求：`clarified_function_requirement.md`

## 系统要求

- 支持 Claude Skill 协议的 Agent 平台，例如 Claude Code、OpenClaw 等
- Skill 本身不依赖外部 MCP
- 辅助脚本需要 Python 3.9+

## License

MIT
