"""Regression tests for abstract counting and package scope."""

import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from audit_formal_package import EXPECTED, W, abstract_text, audit


class AbstractTests(unittest.TestCase):
    def test_body_then_figure_is_not_discarded(self):
        self.assertEqual(abstract_text(["正文。", "摘要附图：图1。"]), "正文。")

    def test_multiple_body_paragraphs(self):
        self.assertEqual(abstract_text(["第一段。", "第二段。"]), "第一段。第二段。")

    def test_recognized_headings_only(self):
        self.assertEqual(
            abstract_text(["说 明 书 摘 要", "一种控制方法", "正文。"], "一种控制方法"),
            "正文。",
        )
        self.assertEqual(abstract_text(["未知标题", "正文。"]), "未知标题正文。")

    def test_single_body_and_figure_prefixed_prose(self):
        self.assertEqual(abstract_text(["正文。"]), "正文。")
        self.assertEqual(abstract_text(["摘要附图：图1。另有正文。"]), "摘要附图：图1。另有正文。")

    def test_empty(self):
        self.assertEqual(abstract_text([]), "")
        self.assertEqual(abstract_text(["摘要", "摘要附图：图1。"]), "")

    def test_audit_count_boundaries_and_extra_document(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for key, name in EXPECTED.items():
                self.write_docx(root / name, ["一种控制方法"] if key == "specification" else ["图1"])
            self.write_docx(root / "请求书.docx", ["请求书"])
            self.write_docx(root / "~$说明书.docx", ["lock"])
            for count, expected in [(0, "FAIL"), (239, "PASS"), (300, "PASS"), (301, "FAIL")]:
                with self.subTest(count=count):
                    self.write_docx(root / EXPECTED["abstract"], ["字" * count, "摘要附图：图1。"])
                    findings = {item["check"]: item for item in audit(root)["findings"]}
                    self.assertEqual(findings["摘要字数"]["status"], expected)
                    self.assertIn(f" {count} 字", findings["摘要字数"]["detail"])
                    self.assertEqual(findings["正式 DOCX 文件名"]["status"], "INFO")
                    self.assertNotIn("~$", findings["正式 DOCX 文件名"]["detail"])
                    self.assertEqual(findings["人工技术与交付核对"]["status"], "MANUAL")

    @staticmethod
    def write_docx(path, paragraphs):
        document = ET.Element(f"{{{W}}}document")
        body = ET.SubElement(document, f"{{{W}}}body")
        for text in paragraphs:
            paragraph = ET.SubElement(body, f"{{{W}}}p")
            run = ET.SubElement(paragraph, f"{{{W}}}r")
            ET.SubElement(run, f"{{{W}}}t").text = text
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("word/document.xml", ET.tostring(document, encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
