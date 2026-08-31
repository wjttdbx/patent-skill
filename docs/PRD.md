# 专利交底与申请文件技能 — 产品说明（PRD 摘要）

## 1. 产品概述

本仓库为符合 [AgentSkills](https://agentskills.io) 习惯的 **Skill**：通过 `SKILL.md` 编排流程，`prompts/` 存放可引用的指令模板，`tools/` 预留可执行脚本扩展。

**目标**：完成专利点挖掘 → 查新 → 技术交底书或正式申请文件包 → 证据、公式、附图与 Word 自检 → 迭代修订。

## 2. 用户流程

```
用户触发（自然语言 / 斜杠指令）
        ↓
Step 1  边界与输入（prompts/intake.md）
        ↓
Step 2  项目扫描（project_scan.md：.docx/.pptx 先转 MD；裸图目录可跳过）
        ↓
Step 3–4 候选专利点 + 融合选定（prompts/patent_points_analyzer.md）
        ↓
Step 5  联网查新（prior_art_search.md：**优先** tools 中国知局 epub 爬虫，失败再 WebSearch）
        ↓
Step 6  摘要预览与确认（prompts/disclosure_preview.md）
        ↓
Step 7  全文交底书（prompts/disclosure_builder.md + template_reference.md）
        ↓
Step 8  内部自检（prompts/disclosure_self_check.md）→ 修订后交付
        ↓
正式包 可选：formal_application_package.md → 四件固定 DOCX + audit_formal_package.py
        ↓
交付   技术交底书按案件名+时间戳；正式申请包按时间戳目录+四个固定文件名
        ↓
持续   意图为改已有稿时：补充材料（merger.md）/ 对话纠正（correction_handler.md）；规则同上；案件目录 **`交底书修订对话记录.md`** 逐条追加（含时间、用户说明摘要），见 `iteration_context.md`
```

## 3. 目录约定

| 路径 | 说明 |
|------|------|
| `SKILL.md` | 唯一入口：触发条件、工具映射、步骤与 prompts 引用 |
| `prompts/` | 分步脚本化说明，由 Agent `Read` 后执行 |
| `references/` | 案件证据台账、质量门禁、公式与 Word 验收 |
| `tools/` | Office 转换、查新、公式修复、mermaid 和正式申请包审计，见 `tools/README.md` |
| `docs/` | PRD、架构学习笔记等 |
| `outputs/` | 用户定稿导出目录；整目录由 `.gitignore` 忽略；可提交的脱敏范例放在 **`examples/`** |
| `examples/` | 随仓库提交的**原材料**示例（如 `example_batch_job_scheduler/knowledge/`）；流程产出在 `outputs/` |

## 4. 约束

- Office 原材料（Word/PPT）：使用本仓库 `tools/docx_to_md.py`、`tools/pptx_to_md.py` 转换后再扫描（见 `SKILL.md`）。
- 交底书正文**不得**包含「自检清单」章节。
- 脱敏要求见 `disclosure_builder.md` / `template_reference.md`。
- 查新结论须与技术问题和技术方案呼应；完整 URL 和检索路径保留在内部台账，正式说明书只转写必要文献标识和客观技术内容。
- 技术交底书默认保留 Markdown 源和 Word 定稿；正式申请包只要求四件 DOCX，版本由时间戳目录区分。
- 支撑核心权利要求或量化效果的实施例必须有真实结果；代表性案例按预先确定的规则选择。

## 5. 环境变量

在 Claude Code、OpenClaw 等环境中，常使用 **`CLAUDE_SKILL_DIR`** 指向技能根目录。使用 Cursor 打开本仓库时，该目录即仓库根目录。
