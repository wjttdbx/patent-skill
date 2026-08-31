#!/usr/bin/env python3
"""Lightweight structural audit for a four-file Chinese patent package."""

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


def audit(package_dir: Path) -> dict:
    files = {key: package_dir / name for key, name in EXPECTED.items()}
    findings = []

    missing = [path.name for path in files.values() if not path.is_file()]
    findings.append(
        finding(
            "四件文件",
            "FAIL" if missing else "PASS",
            f"缺少: {', '.join(missing)}" if missing else "四件齐全",
        )
    )
    if missing:
        return {"package": str(package_dir), "documents": {}, "findings": findings}

    documents = {key: read_docx(path) for key, path in files.items()}
    docx_names = sorted(path.name for path in package_dir.glob("*.docx"))
    extra_docx = sorted(set(docx_names) - set(EXPECTED.values()))
    findings.append(
        finding(
            "正式 DOCX 文件名",
            "WARN" if extra_docx else "PASS",
            f"另有 DOCX: {', '.join(extra_docx)}" if extra_docx else "仅发现四个标准文件名",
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
    abstract_parts = abstract_paragraphs[1:] if len(abstract_paragraphs) > 1 else abstract_paragraphs
    abstract_body = "".join(part for part in abstract_parts if not re.match(r"^摘要附图\s*[：:]", part))
    abstract_chars = len(re.sub(r"\s+", "", abstract_body))
    findings.append(
        finding(
            "摘要字数",
            "PASS" if abstract_chars <= 300 else "FAIL",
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
