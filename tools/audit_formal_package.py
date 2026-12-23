#!/usr/bin/env python3
"""Structural checks for the default technical files, not filing acceptance."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
import zlib
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree as ET


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
EXPECTED = {
    "claims": "100001权利要求书.docx",
    "specification": "100002说明书.docx",
    "drawings": "100003说明书附图.docx",
    "abstract": "100004说明书摘要.docx",
}
PROMOTIONAL_TERMS = ("行业领先", "国际领先", "世界领先", "卓越", "革命性", "完美无缺")


def read_docx(path: Path) -> dict:
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
        media = {i.filename: (i.file_size, i.CRC) for i in archive.infolist()
                 if i.filename.startswith("word/media/") and not i.is_dir()}

    paragraphs = []
    numbered_paragraph_count = 0
    for paragraph in root.iter(f"{{{W}}}p"):
        if paragraph.find(f".//{{{W}}}numPr") is not None:
            numbered_paragraph_count += 1
        text = "".join(
            node.text or ""
            for node in paragraph.iter()
            if node.tag in {f"{{{W}}}t", f"{{{M}}}t"}
        ).strip()
        if text:
            paragraphs.append(text)

    tags = [node.tag for node in root.iter()]
    text = "\n".join(paragraphs)
    return {
        "paragraphs": paragraphs,
        "drawing_text": [
            "".join(t.text or "" for t in p.iter(f"{{{A}}}t"))
            for p in root.iter(f"{{{A}}}p")
        ],
        "text": text,
        "omml_count": tags.count(f"{{{M}}}oMath"),
        "drawing_count": tags.count(f"{{{W}}}drawing") + tags.count(f"{{{W}}}pict"),
        "media_count": len(media),
        "media": media,
        "numbered_paragraph_count": numbered_paragraph_count,
        "raw_latex": bool(re.search(r"\\(?:frac|begin|mathbf|mathbb)|\$\$", text)),
        "figure_numbers": sorted({int(value) for value in re.findall(r"图\s*([0-9]+)", text)}),
    }


def finding(check: str, status: str, detail: str) -> dict:
    return {"check": check, "status": status, "detail": detail}


def abstract_text(paragraphs: list[str], invention_title: str = "") -> str:
    parts = list(paragraphs)
    headings = {"说明书摘要", "摘要"}
    if invention_title:
        headings.add(re.sub(r"\s+", "", invention_title))
    while parts and re.sub(r"\s+", "", parts[0]) in headings:
        parts.pop(0)
    return "".join(
        part for part in parts
        if not re.fullmatch(r"\s*摘要附图\s*[：:]\s*图\s*\d+\s*[。.]?\s*", part)
    )


def compare_versions(files, documents, other):
    rows = []
    for key, path in files.items():
        previous = other / path.name
        if not previous.is_file():
            rows.append(finding(path.name, "WARN", f"{other} 缺件"))
            continue
        current_time, previous_time = (
            datetime.fromtimestamp(p.stat().st_mtime).astimezone().isoformat(timespec="seconds")
            for p in (path, previous)
        )
        if path.read_bytes() == previous.read_bytes():
            result = "字节一致"
        else:
            old = read_docx(previous)
            changed = [label for field, label in (
                ("text", "段落文本"), ("drawing_text", "绘图文本"),
                ("omml_count", "公式数"), ("media", "媒体清单或校验值"),
            ) if documents[key][field] != old[field]]
            result = "文件不同：" + ("、".join(changed) + "有变化" if changed else "所查项目相同，需核对图件、公式与版式")
        rows.append(finding(path.name, "INFO", f"当前 {current_time}，对照 {other} {previous_time}；{result}"))
    return rows


def check_zip(files, archive_path):
    errors = []
    try:
        with zipfile.ZipFile(archive_path) as archive:
            entries = [i for i in archive.infolist() if not i.is_dir()]
            parents = set()
            seen = set()
            for entry in entries:
                parts = entry.filename.replace("\\", "/").split("/")
                name = parts[-1]
                if len(parts) > 2 or any(p in ("", ".", "..") or ":" in p for p in parts):
                    errors.append(f"异常路径 {entry.filename}")
                    continue
                parents.add(tuple(parts[:-1]))
                if name not in files:
                    errors.append(f"多余文件 {entry.filename}")
                elif name in seen:
                    errors.append(f"重名 {name}")
                else:
                    seen.add(name)
                    path = files[name]
                    if entry.file_size != path.stat().st_size or archive.read(entry) != path.read_bytes():
                        errors.append(f"内容不同 {name}")
            if len(parents) > 1:
                errors.append("文件分散在多个目录")
            errors.extend(f"缺少 {name}" for name in sorted(set(files) - seen))
    except (OSError, zipfile.BadZipFile, RuntimeError, EOFError, zlib.error) as exc:
        errors.append(f"无法读取 ZIP：{exc}")
    return finding("交付 ZIP", "FAIL" if errors else "PASS",
                   f"{archive_path}：" + ("；".join(errors) or "仅含技术四件，逐件字节一致"))


def check_terms(documents, terms):
    if not isinstance(terms, dict) or not terms:
        raise ValueError("术语表须为非空 JSON 对象：标准名映射到待查异名数组")
    lookup = {}
    for standard, variants in terms.items():
        if not isinstance(variants, list) or not variants:
            raise ValueError(f"{standard} 需要非空异名数组")
        for term in [standard, *variants]:
            if not isinstance(term, str) or not term.strip() or term in lookup:
                raise ValueError(f"术语为空、类型错误或重复：{term!r}")
            lookup[term] = standard
    # Prefer the longest literal, e.g. do not flag a short alias inside its canonical form.
    pattern = re.compile("|".join(map(re.escape, sorted(lookup, key=len, reverse=True))))
    hits = []
    for key, doc in documents.items():
        for field, label in (("paragraphs", "非空段"), ("drawing_text", "绘图段")):
            for index, paragraph in enumerate(doc[field], 1):
                for term in dict.fromkeys(pattern.findall(paragraph)):
                    if term != lookup[term]:
                        hits.append(f"{EXPECTED[key]} {label}{index}：{term}（标准名：{lookup[term]}）")
    return finding("术语异名", "WARN" if hits else "PASS",
                   ("；".join(hits) or "未命中指定异名") + "；图片内文字需人工核对")


def audit(package_dir: Path, *, compare=(), archive=None, terms=None) -> dict:
    files = {key: package_dir / name for key, name in EXPECTED.items()}
    findings = []

    missing = [path.name for path in files.values() if not path.is_file()]
    findings.append(
        finding(
            "技术四件文件",
            "FAIL" if missing else "PASS",
            f"缺少: {', '.join(missing)}" if missing else "四件齐全",
        )
    )
    if missing:
        return {"package": str(package_dir), "documents": {}, "findings": findings}

    documents = {key: read_docx(path) for key, path in files.items()}
    for other in compare:
        if not other.is_dir():
            raise ValueError(f"对照目录不存在：{other}")
        findings.extend(compare_versions(files, documents, other))
    if archive is not None:
        findings.append(check_zip({path.name: path for path in files.values()}, archive))
    if terms is not None:
        findings.append(check_terms(documents, terms))
    docx_names = sorted(
        path.name for path in package_dir.glob("*.docx")
        if not path.name.startswith("~$")
    )
    extra_docx = sorted(set(docx_names) - set(EXPECTED.values()))
    findings.append(
        finding(
            "正式 DOCX 文件名",
            "INFO" if extra_docx else "PASS",
            f"另有 DOCX，按交付清单人工核对: {', '.join(extra_docx)}" if extra_docx else "发现四个默认技术文件名",
        )
    )

    spec = documents["specification"]
    drawings = documents["drawings"]
    findings.append(
        finding(
            "图片集中",
            "PASS" if spec["drawing_count"] == 0 and drawings["drawing_count"] > 0 else "FAIL",
            f"说明书图片对象={spec['drawing_count']}，附图文件图片对象={drawings['drawing_count']}",
        )
    )

    spec_figures = spec["figure_numbers"]
    drawing_figures = drawings["figure_numbers"]
    findings.append(
        finding(
            "图号闭环",
            "PASS" if spec_figures and spec_figures == drawing_figures else "FAIL",
            f"说明书={spec_figures}，附图={drawing_figures}"
            + ("；附图有图片但未提取到图号，请逐图核对，不能据此断定缺图"
               if drawings["drawing_count"] and not drawing_figures else ""),
        )
    )

    claim_numbers = []
    for paragraph in documents["claims"]["paragraphs"]:
        match = re.match(r"^\s*([0-9]+)[.、．]", paragraph)
        if match:
            claim_numbers.append(int(match.group(1)))
    claim_count = max(max(claim_numbers, default=0), documents["claims"]["numbered_paragraph_count"])
    findings.append(
        finding(
            "权利要求数量",
            "WARN" if claim_count > 10 else "PASS",
            f"{claim_count} 项" + ("；超过 10 项，需提示附加费" if claim_count > 10 else ""),
        )
    )

    abstract_paragraphs = documents["abstract"]["paragraphs"]
    spec_paragraphs = spec["paragraphs"]
    invention_title = spec_paragraphs[0] if spec_paragraphs else ""
    if (len(invention_title) > 60 or re.search(r"[。；！？]", invention_title)
            or invention_title in {"说明书", "技术领域", "背景技术"}):
        invention_title = ""
    abstract_body = abstract_text(abstract_paragraphs, invention_title)
    abstract_chars = len(re.sub(r"\s+", "", abstract_body))
    findings.append(
        finding(
            "摘要字数",
            "PASS" if 0 < abstract_chars <= 300 else "FAIL",
            f"正文按非空白字符计 {abstract_chars} 字",
        )
    )

    promotional = [term for term in PROMOTIONAL_TERMS if term in abstract_body]
    findings.append(
        finding(
            "摘要宣传用语",
            "WARN" if promotional else "PASS",
            f"需人工复核: {', '.join(promotional)}" if promotional else "未命中内置高风险词",
        )
    )

    raw_latex_docs = [EXPECTED[key] for key, value in documents.items() if value["raw_latex"]]
    findings.append(
        finding(
            "原始 LaTeX",
            "FAIL" if raw_latex_docs else "PASS",
            f"发现于: {', '.join(raw_latex_docs)}" if raw_latex_docs else "未发现常见原始 LaTeX 标记",
        )
    )

    findings.append(
        finding(
            "OMML 公式节点",
            "INFO",
            f"权利要求书={documents['claims']['omml_count']}，说明书={spec['omml_count']}",
        )
    )

    if spec_figures:
        findings.append(
            finding(
                "摘要附图",
                "MANUAL",
                "说明书含附图；请在提交材料中指定一幅摘要附图并检查 4 cm × 6 cm 可读性",
            )
        )

    findings.append(finding(
        "人工技术与交付核对", "MANUAL",
        "核对设计理由、步骤对应、公开支持、公式编号与引用、视觉效果及交付清单；"
        "结构检查通过不代表技术效果已验证、材料可直接提交或具备可授权性",
    ))

    summary = {}
    for key, value in documents.items():
        summary[key] = {
            "paragraphs": len(value["paragraphs"]),
            "omml": value["omml_count"],
            "drawings": value["drawing_count"],
            "media": value["media_count"],
            "figures": value["figure_numbers"],
        }
    return {"package": str(package_dir), "documents": summary, "findings": findings}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("package_dir", type=Path)
    parser.add_argument("--compare", type=Path, action="append", default=[], help="同案对照目录，可重复")
    parser.add_argument("--zip", type=Path, help="仅含四件的交付 ZIP")
    parser.add_argument("--terms", type=Path, help="UTF-8 JSON 术语表")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        terms = json.loads(args.terms.read_text(encoding="utf-8-sig")) if args.terms else None
        if args.terms and terms is None:
            raise ValueError("术语表不能为 null")
        result = audit(args.package_dir.resolve(), compare=args.compare, archive=args.zip, terms=terms)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, ET.ParseError, RuntimeError, EOFError, zlib.error) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["package"])
        for item in result["findings"]:
            print(f"[{item['status']}] {item['check']}: {item['detail']}")

    return 1 if any(item["status"] == "FAIL" for item in result["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
