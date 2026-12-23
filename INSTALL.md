# 安装与更新

本仓库根目录就是技能目录。只安装到需要的宿主和作用域，目录名使用 `patent-disclosure-skill`，不要再嵌套一层仓库名。已有同名目录时先看[更新已有安装](#更新已有安装)。

## 选一个安装位置

| 宿主 | 用户级目录 | 项目级目录（相对项目根） |
|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `~/.agents/skills/patent-disclosure-skill` | `.agents/skills/patent-disclosure-skill` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/patent-disclosure-skill` | `.claude/skills/patent-disclosure-skill` |
| [Cursor](https://cursor.com/docs/context/skills) | `~/.cursor/skills/patent-disclosure-skill` | `.cursor/skills/patent-disclosure-skill` |

以下以 Codex 用户级安装为例，Windows PowerShell、macOS 和 Linux 均可使用。其他宿主换用表中目录；项目级安装先进入项目根目录。

```bash
git clone https://github.com/wjttdbx/patent-skill.git "$HOME/.agents/skills/patent-disclosure-skill"
cd "$HOME/.agents/skills/patent-disclosure-skill"
```

也可将仓库副本放入目标目录，确保 `SKILL.md` 与 `agents/`、`prompts/`、`references/`、`tools/` 同级。重新打开宿主会话，检查能否选到 `patent-disclosure-skill`。若未识别，先检查路径、重复安装以及目录是否多套了一层。

**不要在仓库根运行 `npm install` 来安装绘图依赖。** 根包的 `postinstall` 会调用 [install.js](install.js)，向 Claude Code、Cursor 和 Codex 三个用户目录复制文件，并覆盖同名文件。只需要 Mermaid 时使用下方的 `--prefix tools` 命令。

## 更新已有安装

- **Git 克隆**：进入技能目录，先运行 `git rev-parse --show-toplevel`，确认显示的是该技能目录而不是外层项目。用 `git remote -v` 确认来源，`git status --short --branch` 检查分支与本地修改。仅当工作区干净且跟踪正确的上游分支时运行 `git pull --ff-only`。存在本地定制或分叉时先比较，不强制覆盖。
- **复制或解压安装**：将新版本放在技能目录之外，对比入口、提示词、参考文件、工具和界面配置，保留本地定制和案件资料，再同步匹配的版本。不要只替换 `SKILL.md`。

## 按任务安装依赖

下列命令均从技能根目录运行。使用 Python 3.9 或更高版本；若系统使用 `python3` 或 `py`，请统一替换命令中的 `python`。第三方依赖建议安装到独立虚拟环境。

### 只核对技术四件

只需 Python 标准库。以下命令显示可用参数，随后用临时构造的四件测试版本、术语和 ZIP 核对，不读取真实案件：

```bash
python -X utf8 tools/audit_formal_package.py --help
python -X utf8 -m unittest discover -s tools -p "test_audit_formal_package.py"
```

在实际案件上使用时，将路径替换为包含四个默认 DOCX 的目录，不能传其上级的多个案件目录。参见[命令和术语表示例](tools/README.md#四件核对命令)。

### 读取 Office 材料或生成 Word

```bash
python -m pip install -r requirements.txt
```

这会安装 DOCX、PPTX 提取和普通 Word 输出依赖。含行内或独立公式的稿件还需 [Pandoc](https://pandoc.org/installing.html) 或等价 OMML 工具；选择 Pandoc 时用 `pandoc --version` 确认可用。按[公式定稿流程](references/formula-and-docx.md)核对公式内容与实际页面，不能仅凭文件生成成功验收。

### 渲染 Mermaid 图

安装 Node.js 和 npm 后运行：

```bash
npm --prefix tools install
```

若提示找不到浏览器，进入 `tools/` 后运行 `npx puppeteer browsers install chrome-headless-shell`。含公式稿先用 `mermaid_render.py --strict --no-docx` 渲染图，再生成原生公式 Word；普通无公式稿可用 `--strict` 直接输出 Word。

### 可选的国知局公布公告检索

```bash
python -m pip install -r tools/requirements-cnipa.txt
python -m playwright install chromium
```

这组依赖与四件核对无关。站点不可用或未安装时，按[查新流程](prompts/prior_art_search.md)改用其他可核验来源，记录覆盖缺口。Windows 中文终端乱码时可使用 `python -X utf8` 运行脚本。

### 电子申报准备

以上安装不包含申报客户端或 XML 转换器。按[技术稿和申报文件的区别](prompts/formal_application_package.md)另备转换工具，核对 XML、配套资源及系统预览。
