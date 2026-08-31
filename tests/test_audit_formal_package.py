from pathlib import Path
import importlib.util
import zipfile


MODULE_PATH = Path(__file__).parents[1] / "tools" / "audit_formal_package.py"
SPEC = importlib.util.spec_from_file_location("audit_formal_package", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def _write_docx(path: Path, paragraphs: list[str], drawing_count: int = 0) -> None:
    body = "".join(
        f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>" for text in paragraphs
    )
    body += "".join("<w:p><w:r><w:drawing/></w:r></w:p>" for _ in range(drawing_count))
    document = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body}</w:body></w:document>"
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", document)


def test_valid_four_file_package_passes_structural_checks(tmp_path: Path) -> None:
    _write_docx(tmp_path / MODULE.EXPECTED["claims"], ["1. 一种方法。", "2. 根据权利要求1所述的方法。"])
    _write_docx(tmp_path / MODULE.EXPECTED["specification"], ["附图说明", "图1为流程图。"])
    _write_docx(tmp_path / MODULE.EXPECTED["drawings"], ["图1 流程图"], drawing_count=1)
    _write_docx(tmp_path / MODULE.EXPECTED["abstract"], ["一种方法", "本发明涉及一种可实施的方法。"])

    result = MODULE.audit(tmp_path)
    statuses = {item["check"]: item["status"] for item in result["findings"]}

    assert statuses["四件文件"] == "PASS"
    assert statuses["图片集中"] == "PASS"
    assert statuses["图号闭环"] == "PASS"
    assert statuses["摘要字数"] == "PASS"
    assert not any(item["status"] == "FAIL" for item in result["findings"])
