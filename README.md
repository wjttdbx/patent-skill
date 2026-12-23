# 中国发明专利交底与申请文件工作流

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
**v1.14.0** · [安装与更新](INSTALL.md) · [技能入口](SKILL.md) · [工具说明](tools/README.md) · [示例材料](examples/README.md)

从设计文档、代码、试验结果或已有专利稿出发，梳理发明点、查找现有技术、撰写交底书，或修订交给代理师的 Word 技术稿。已有多版文件时，也可以只核对版本、术语和压缩包，不改动原稿。

## 快速开始

以 Codex 用户级安装为例，在终端执行：

```bash
git clone https://github.com/wjttdbx/patent-skill.git "$HOME/.agents/skills/patent-disclosure-skill"
```

已有安装请先按[更新说明](INSTALL.md#更新已有安装)检查本地修改。Claude Code、Cursor、Office 转换、Mermaid、Pandoc 和查新依赖见 [INSTALL.md](INSTALL.md)。只运行四件核对脚本需要 Python，不需要安装 Office、Node.js 或第三方 Python 包。

把示例中的路径换成实际案件目录，向 Agent 描述本次目标：

- **选发明点**：「读取项目设计和试验记录，比较可保护的技术方案，给出最值得写进独立权利要求的区别特征及证据。先不写交底书。」
- **修订申请稿**：「以审定稿为底本，根据代理师意见修订。案件已经提交，请逐项标明原始申请中的支持位置。」
- **只查版本**：「比较同案的 v1、v2、v3 和散件，找出最新完整工作稿，检查发给代理师的 ZIP 有没有混入旧版。不要改文件。」

## v1.14.0 新增核对功能

在技能根目录运行。每个目录只放同一案件的一个版本，三个选项可独立使用：

```bash
python tools/audit_formal_package.py "案件/审阅稿" --compare "案件/上版" --terms "案件/术语.json" --zip "案件/交付.zip"
```

| 问题 | 脚本提供的证据 | 仍需核对 |
|---|---|---|
| 哪一版有变化？ | `--compare` 可重复指定，逐件比较修改时间、文件字节、段落和绘图文本、公式数量、媒体清单与校验值 | 结合修订记录、散件、公式和图件判断哪版有效，不能按时间自动定稿 |
| 改名是否遗漏？ | `--terms` 按案件词表在四件中定位旧称，给出文件和段序 | 简称、引文和图片内的文字需要人工判断 |
| ZIP 是否装对？ | `--zip` 检查缺件、重名、多余文件、路径和逐件字节一致性 | 一致只说明压缩包与指定目录相符，不能证明已经提交 |

术语表示例：`{"状态估计器": ["状态估计模块", "估计单元"]}`。详细格式、退出码和 JSON 输出见[四件核对命令](tools/README.md#四件核对命令)。

## 撰写与审阅

| 环节 | 做法 |
|---|---|
| 项目取证 | [案件台账](references/evidence-ledger.md)分开记录来源、实现、产物、验证、边界和未完成项，逐项追溯权利要求、数字和附图。 |
| 查新 | [查新流程](prompts/prior_art_search.md)记录检索式、基准日、公开日和覆盖范围。摘要只作初筛，关键文献回到全文逐特征对照，分别给出新颖性和创造性初步意见。 |
| 说明书与权利要求 | [技术叙事](references/technical-narrative.md)解释设计理由、输入输出与环节关系。[权利要求](prompts/claims_drafting.md)围绕区别特征组织，区分数学性质和实测效果。 |
| 公式与附图 | 符号在首次出现处释义。含公式稿用 Pandoc 或等价工具生成 Word 原生 OMML，逐式对照并检查版面。Mermaid 图先单独渲染，详见[公式与 Word 定稿](references/formula-and-docx.md)。 |
| 迭代修订 | [申请前后修订](prompts/iteration_context.md)区分工作底本和已提交的原始文件。申请前可据证补充，申请后逐项定位原始公开依据。 |

## 交付范围

**代理师审阅稿**默认按版本目录保留以下四件，文件名可按约定调整。脚本的自动核对使用下列默认名称：

```text
审阅稿/
├── 100001权利要求书.docx
├── 100002说明书.docx
├── 100003说明书附图.docx
└── 100004说明书摘要.docx
```

**电子申报**另按[申报准备流程](prompts/formal_application_package.md)核对请求书、必要附件和摘要附图，使用适用的转换工具制作 XML，再与审定稿逐件对照系统预览。四件 DOCX 或其 ZIP 不是完整申报材料，核对脚本不会转换 XML 或提交申请。

## 示例与项目结构

[虚构案例](examples/README.md)提供练习材料。技能由 `SKILL.md` 路由，`prompts/` 保存分步流程，`references/` 保存核对规范，`tools/` 提供辅助脚本，`agents/openai.yaml` 提供界面信息。案件原稿、检索台账和交付文件应保存在自己的案件目录中。

<details>
<summary>交底书初稿与迭代示例</summary>

![带时间戳的交底书和附图目录](docs/效果例-初版生成.jpg)

![多版交底书和修订记录](docs/效果例-迭代更新.jpg)

</details>

[MIT License](LICENSE) © [handsomestWei](https://github.com/handsomestWei/)
