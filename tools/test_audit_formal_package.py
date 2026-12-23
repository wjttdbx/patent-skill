"""Regression tests for abstract counting and package scope."""

import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from audit_formal_package import A, EXPECTED, W, abstract_text, audit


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


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.archive = self.root / "交付.zip"
        for name in EXPECTED.values():
            AbstractTests.write_docx(self.root / name, ["状态估计器"])

    def pack(self, entries):
        with zipfile.ZipFile(self.archive, "w") as archive:
            for name, content in entries:
                archive.writestr(name, content)
        return next(f for f in audit(self.root, archive=self.archive)["findings"]
                    if f["check"] == "交付 ZIP")

    def test_zip_layout_and_bytes(self):
        files = [(n, (self.root / n).read_bytes()) for n in EXPECTED.values()]
        self.assertEqual(self.pack(files)["status"], "PASS")
        self.assertEqual(self.pack([("案一/" + n, b) for n, b in files])["status"], "PASS")
        name, data = files[0]
        for cases in (files[1:], files + [("旧版/" + name, data)], files + [("~$x.docx", b"")],
                      [("a/" + name, data)] + files[1:], [("../" + name, data)] + files[1:],
                      [(name, bytes(len(data)))] + files[1:]):
            self.assertEqual(self.pack(cases)["status"], "FAIL")
        self.archive.write_bytes(b"bad")
        self.assertIn("FAIL", [f["status"] for f in audit(self.root, archive=self.archive)["findings"]
                               if f["check"] == "交付 ZIP"])

    def test_compare_distinguishes_text_media_and_missing(self):
        old = self.root / "old"
        old.mkdir()
        for key in ("claims", "specification", "drawings"):
            name = EXPECTED[key]
            (old / name).write_bytes((self.root / name).read_bytes())
        AbstractTests.write_docx(old / EXPECTED["specification"], ["旧称"])
        with zipfile.ZipFile(old / EXPECTED["drawings"], "a") as z:
            z.writestr("word/media/img.png", b"image")
        rows = {f["check"]: f for f in audit(self.root, compare=[old])["findings"]}
        self.assertIn("字节一致", rows[EXPECTED["claims"]]["detail"])
        self.assertIn("段落文本", rows[EXPECTED["specification"]]["detail"])
        self.assertIn("媒体", rows[EXPECTED["drawings"]]["detail"])
        self.assertEqual(rows[EXPECTED["abstract"]]["status"], "WARN")

    def test_case_terms_and_drawing_text(self):
        terms = {"状态估计器": ["估计器", "估计模块"]}
        def check():
            return next(f for f in audit(self.root, terms=terms)["findings"] if f["check"] == "术语异名")
        self.assertEqual(check()["status"], "PASS")
        AbstractTests.write_docx(self.root / EXPECTED["claims"], ["估计器"])
        with zipfile.ZipFile(self.root / EXPECTED["drawings"], "w") as archive:
            xml = f'<a:p xmlns:a="{A}"><a:r><a:t>估计</a:t></a:r><a:r><a:t>模块</a:t></a:r></a:p>'
            archive.writestr("word/document.xml", xml)
        result = check()
        self.assertEqual(result["status"], "WARN")
        self.assertIn("权利要求书.docx 非空段1", result["detail"])
        self.assertIn("说明书附图.docx 绘图段1：估计模块", result["detail"])
        for invalid in ({}, {"标准": ["标准"]}, {"甲": ["乙"], "乙": ["丙"]}, {"甲": "乙"}):
            with self.assertRaises(ValueError):
                audit(self.root, terms=invalid)


if __name__ == "__main__":
    unittest.main()
