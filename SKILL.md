---
name: patent-disclosure-skill
description: "把项目材料转成中国发明专利交底书或正式申请文件包，并支持专利点挖掘、现有技术检索、权利要求保护点收束、已有稿件增量修订、实施例结果与附图补强，以及公式、符号、参数一致性审计和含 Word 原生公式的 DOCX 定稿。用于用户提到专利挖掘、专利点、技术交底书、说明书、权利要求书、说明书附图、摘要、查新、公式修复或专利 Word 导出时。"
license: MIT
metadata:
  version: "1.12.0"
  argument-hint: "[可选：项目路径、技术主题或已有专利文件]"
allowed-tools: Read, Write, Edit, Grep, Glob, WebSearch, Bash
---

# 中国专利交底与申请文件工作流

先读取项目事实、历史版本、源数据和已有稿件，再形成结论。默认输出简体中文；用户指定其他语言时遵从用户要求。

## 核心原则

1. 先建立案件证据台账，按 `[来源] [实现] [产物] [验证] [边界] [未完成]` 区分证据强度；使用 `references/evidence-ledger.md` 的权利要求、符号、数字和附图登记表，不脱离证据自由发挥。
2. 优先保住一个可清楚复述的主发明点。独立权利要求围绕“区别特征—技术效果—项目证据—说明书支持”收束；通用算法、常规初始化、标准公式和公知模块只承担完整技术链路中的必要角色。
3. 将 T-P-E 闭环、创造性三步法、充分公开和支持性作为质量门禁；按需读取 `references/cn-patent-quality.md`。
4. 对动力学、运动学、控制、估计或算法模型类发明，发明内容的步骤 S1 先建立完整核心模型，不得只写“初始化”。每个符号在首次出现处定义物理意义；必要时同时写明维数、单位、坐标系、正方向、时间口径和适用条件。
5. 至少一个主实施例必须闭合“输入与参数→可复现执行→原始结果→图表/指标→技术效果”。凡支撑量化效果或核心权利要求的实施例都要给出真实实施、试验或已运行仿真结果；纯结构替代实施方式可以描述性公开，但不得借此宣称未经验证的量化效果。
6. 结果图和正文数字必须回溯到同一数据或运行产物。代表性案例的筛选条件应在结果选择前确定并保留候选池，不得看完结果后只挑最好案例或手工美化数据。
7. 正式申请文件按 `100001权利要求书`、`100002说明书`、`100003说明书附图`、`100004说明书摘要` 分件。说明书只保留附图说明和图号引用，全部图件集中放入说明书附图文件；图题、正文语义和实际图形内容必须一致。
8. 图件默认使用清晰黑白线图；颜色承载必要技术信息时可以使用彩色，但仍应保证灰度打印可辨识。摘要有附图时须指定摘要附图并检查缩小后的可读性。
9. 内部查新台账保存完整 URL、检索式、摘要理解和未覆盖范围；正式申请文件正文不机械粘贴网址或检索过程，只按需要引证最接近现有技术的文献标识并陈述客观缺陷。
10. 版本规则按产物类型区分：技术交底书以带时间戳的新文件留档；正式申请包在带时间戳的目录内使用固定四件文件名。Markdown 可作为内部可编辑源，DOCX 才是正式交付件，不强制把内部 Markdown 一并交付。

## 路由

| 场景 | 读取顺序 | 结果 |
|---|---|---|
| 新案件，筛选专利点 | `prompts/intake.md` -> `project_scan.md` -> `patent_points_analyzer.md` -> `references/evidence-ledger.md` | 候选专利点、证据与推荐主方向 |
| 新案件，形成完整交底书 | 上一路线后继续 `prior_art_search.md` -> `cn-patent-quality.md` -> `disclosure_preview.md` -> `disclosure_builder.md` -> `template_reference.md` -> `claims_drafting.md` -> `disclosure_self_check.md` | 可编辑源与经验证的 DOCX 定稿 |
| 已有交底书或申请包，增量修订 | `prompts/iteration_context.md` -> `prompts/merger.md` 或 `prompts/correction_handler.md` | 新版本、修订记录与证据台账更新 |
| 公式或 Word 显示异常 | `references/formula-and-docx.md`，必要时使用 `tools/fix_formulas.py` | 符号统一、DOCX 原生公式和渲染验证 |
| 正式申请文件包 | `prompts/formal_application_package.md` -> `claims_drafting.md` -> `disclosure_self_check.md` -> `references/formula-and-docx.md` | 四件分立、相互一致的申请文件 |

## 工具使用

- 扫描 `.docx` 或 `.pptx`：按需使用 `tools/docx_to_md.py`、`tools/pptx_to_md.py`。缺少依赖时查看 `requirements.txt`，不要静默跳过 Office 材料。
- 国知局检索：先读取 `prompts/prior_art_search.md`；站点不可用时降级到可核验的联网来源并说明覆盖边界。
- Mermaid：使用 `tools/mermaid_render.py` 渲染。正文保留 fenced Mermaid 源码，定稿插入可读图片。
- 公式预处理：`tools/fix_formulas.py` 只用于把旧稿中的公式围栏转成 `$$` LaTeX；不要把普通代码块当公式。
- DOCX：公式密集稿必须生成可编辑 OMML，并检查 `word/document.xml` 和实际渲染；不得只确认文件存在。
- 正式包轻量验收：运行 `tools/audit_formal_package.py <申请包目录>`，再人工检查逐页版式、图中文字、公式和摘要附图。
- 迭代留档：使用 `tools/iteration_dialog_log.py` 或等价方式追加案件修订记录。

## 强制门禁

```text
□ 已判断任务是新案、迭代、筛专利点、纠错还是正式申请包
□ 已建立证据台账，并区分事实、产物、验证、边界和未完成项
□ 已执行或明确说明未执行现有技术检索；内部检索证据可回溯
□ 主发明点能用一句话说明，独权包含核心区别特征且有实施支持
□ 模型类方案的 S1 已建立完整模型，符号均在首次出现处定义
□ 主实施例及量化效果有真实结果，数字、图表和判定口径可回溯
□ 代表性案例有预先确定的筛选规则，不存在结果导向挑选或手工改数
□ 背景技术、发明内容、权利要求、实施例、摘要之间的 T-P-E 一致
□ 正式包四件分立；所有图只在说明书附图中，图号、图题和语义一致
□ 摘要字数、摘要附图、权项数量提醒、OMML 和逐页视觉效果已检查
□ 新版本已按产物类型留档，正文中没有自检清单、skill 说明或虚构来源
```

## 项目

项目仓库为 `wjttdbx/patent-skill`，许可证见根目录 `LICENSE`。
