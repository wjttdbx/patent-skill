#!/usr/bin/env python3
"""Structural checks for the default technical files, not filing acceptance."""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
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
        media_count = sum(name.startswith("word/media/") for name in archive.namelist())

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
        "text": text,
        "omml_count": tags.count(f"{{{M}}}oMath"),
        "drawing_count": tags.count(f"{{{W}}}drawing") + tags.count(f"{{{W}}}pict"),
        "media_count": media_count,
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


def audit(package_dir: Path) -> dict:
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
            f"说明书={spec_figures}，附图={drawing_figures}",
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
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    result = audit(args.package_dir.resolve())
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["package"])
        for item in result["findings"]:
            print(f"[{item['status']}] {item['check']}: {item['detail']}")

    return 1 if any(item["status"] == "FAIL" for item in result["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
