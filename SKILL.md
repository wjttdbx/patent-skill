---
name: patent-disclosure-skill
description: 用于中国发明专利的技术交底、查新、权利要求、申请前后修订、版本比对、技术四件术语与 ZIP 核对、DOCX 公式核验及电子申报 XML 准备。普通摘要、论文公式修复和通用压缩包检查不触发。
license: MIT
metadata:
  version: "1.14.0"
  argument-hint: "[可选：项目路径、技术主题或已有专利文件]"
allowed-tools: Read, Write, Edit, Grep, Glob, WebSearch, Bash
---


# 中国专利交底与申请文件工作流

先读取项目事实、历史版本、源数据和已有稿件，再形成结论。默认输出简体中文；用户指定其他语言时遵从用户要求。

只问版本、术语或包内文件是否一致时，按下表只读核对，说明检索范围、差异和可确认的版本，不生成修订稿、不改案件台账。下列撰写与交付门禁按实际任务适用。

## 核心原则

1. 先建立案件证据台账，按 `[来源] [实现] [产物] [验证] [边界] [未完成]` 区分证据强度；使用 `references/evidence-ledger.md` 的权利要求、符号、数字和附图登记表，不脱离证据自由发挥。
2. 优先保住一个可清楚复述的主发明点。独立权利要求围绕“区别特征—技术效果—项目证据—说明书支持”收束；通用算法、常规初始化、标准公式和公知模块只承担完整技术链路中的必要角色。
3. 将 T-P-E 闭环、创造性三步法、充分公开和支持性作为质量门禁；按需读取 `references/cn-patent-quality.md`。
4. 形成或实质修订方案时读取 `references/technical-narrative.md`，说明核心环节的设计理由、输入输出和相互作用，统一发明内容、实施方式及流程图的步骤。按 `references/formula-and-docx.md` 在首次出现的原处逐一说明所有字母的物理意义。纯数学符号说明数学含义及在本方案中的作用。
5. 至少一个主实施例给出完整可实施路径。区分充分公开、数学性质和实验效果：推导注明前提，量化性能与经验性优势须有真实可追溯结果，不能以结构性质代替性能验证，也不把全部公开内容一律绑定已运行仿真。
6. 结果图和正文数字必须回溯到同一数据或运行产物。代表性案例的筛选条件应在结果选择前确定并保留候选池，不得看完结果后只挑最好案例或手工美化数据。
7. 默认技术文件包按 `100001权利要求书`、`100002说明书`、`100003说明书附图`、`100004说明书摘要` 分件，不把技术四件等同于完整申报材料。请求书、摘要附图独立件等按交付目标及已核验的提交要求配置。说明书中的实际图件集中放入说明书附图，正文保留图号引用；摘要附图可按要求单独交付。
8. 图件默认使用清晰黑白线图；颜色承载必要技术信息时可以使用彩色，但仍应保证灰度打印可辨识。摘要有附图时须指定摘要附图并检查缩小后的可读性。
9. 摘要用于检索初筛。影响独立权利要求的文献须核对判断基准日、文献公开日及全文，逐项定位技术特征，分开记录新颖性和创造性的初步意见。完整证据留在案件台账。
10. 交底书以带时间戳的新文件留档。正式技术稿按版本目录分件，采用约定或用户指定的文件名。DOCX 可交代理师审阅，电子申报另按 `prompts/formal_application_package.md` 制作并核对国知局 XML。内部 Markdown 按交付需求提供。

## 路由

| 场景 | 读取顺序 | 结果 |
|---|---|---|
| 查最新稿、比对版本、查异名或核对 ZIP | `prompts/iteration_context.md` 的版本核对段 → `tools/README.md` 的四件核对命令 | 分案说明工作稿、交付包和提交依据，列出不一致的文件及位置 |
| 新案件，筛选专利点 | `prompts/intake.md` -> `project_scan.md` -> `patent_points_analyzer.md` -> `references/evidence-ledger.md` | 候选专利点、证据与推荐主方向 |
| 新案件，形成完整交底书 | 上一路线后继续 `prior_art_search.md` -> `cn-patent-quality.md` -> `disclosure_preview.md` -> `disclosure_builder.md` -> `template_reference.md` -> `claims_drafting.md` -> `disclosure_self_check.md` | 可编辑源与经验证的 DOCX 定稿 |
| 已有交底书或申请文件修订 | `prompts/iteration_context.md` → `prompts/merger.md` 或 `prompts/correction_handler.md` | 申请前可据证补充。申请后逐项定位原始申请依据，再形成修订稿 |
| 专利公式或 Word 异常 | `references/formula-and-docx.md` | 核对符号的首次释义，用 Pandoc 或等价 OMML 路径生成并验证 Word |
| 代理师审稿或电子申报文件 | `prompts/formal_application_package.md` → `prompts/claims_drafting.md` → `prompts/disclosure_self_check.md` | 按目标交付审阅 DOCX 或经转换和对照核验的申报 XML |

## 工具使用

- 扫描 `.docx` 或 `.pptx`：按需使用 `tools/docx_to_md.py`、`tools/pptx_to_md.py`。缺少依赖时查看 `requirements.txt`，不要静默跳过 Office 材料。
- 国知局检索：先读取 `prompts/prior_art_search.md`；站点不可用时降级到可核验的联网来源并说明覆盖边界。
- Mermaid 图在内部源保留围栏，定稿渲染为图片。含任一行内或独立公式的稿件按 `references/formula-and-docx.md` 的默认命令生成 Word，有图时先用 `mermaid_render.py --strict --no-docx`。
- 旧稿公式围栏按需用 `tools/fix_formulas.py` 转换。对照原式核验 Word 原生公式（OMML）的数量、内容与实际版面。
- 代理师审阅四件运行 `tools/audit_formal_package.py <四件目录>` 辅助检查。按需加 `--compare` 比对同案版本、`--terms` 查异名、`--zip` 核对交付压缩包。另验图内文字和实际版面；电子申报须另验转换后的 XML 与系统预览。
- 迭代留档：使用 `tools/iteration_dialog_log.py` 或等价方式追加案件修订记录。

## 强制门禁

```text
□ 已判断任务是新案、迭代、筛专利点、纠错还是正式申请包
□ 已建立证据台账，并区分事实、产物、验证、边界和未完成项
□ 涉及保护范围的查新有日期、关键文献全文定位和逐特征对照，缺失证据已标待核
□ 独权的核心特征有说明书支持。已提交案件的每项实质修改另有原始申请依据
□ 必要模型与环节关系清楚。逐一核对所有字母在第一次出现处的释义，包括上下标、图表和公式
□ 主实施例可实施；推导与实测结论分开，量化性能、图表和判定口径可回溯
□ 代表性案例有预先确定的筛选规则，不存在结果导向挑选或手工改数
□ 背景技术、发明内容、权利要求、实施例、摘要之间的 T-P-E 一致
□ 已按交付目的核对技术文件与申报材料，图号、图义与公式引用一致
□ 摘要、权项和 Word 版面已检查。含公式稿完成 OMML 对照，电子申报件另经 XML 转换和预览核验
□ 新版本已按产物类型留档，正文中没有自检清单、skill 说明或虚构来源
```

## 来源

本版本合并了本地定制流程与 `wjttdbx/patent-skill` 的提示词和工具。上游版本与许可证信息见 `references/upstream-origin.md` 和根目录 `LICENSE`。
