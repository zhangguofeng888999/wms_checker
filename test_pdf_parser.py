# test_pdf_parser.py —— PDF 解析器离线单元测试（0 Token，内含 1 处暗坑，请找出并修复）
import os
import tempfile
import unittest
import pymupdf
from pdf_parser import create_sample_sop_pdf, extract_pdf_chunks


class TestPdfParser(unittest.TestCase):
    def test_pdf_chunks_have_pages_and_source(self):
        """测试1：3页仓储制度PDF应完整切出第1、2、3页，且每块带文件名与页码"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            pdf_path = os.path.join(tmp_dir, "demo_sop.pdf")
            create_sample_sop_pdf(pdf_path)

            chunks = extract_pdf_chunks(pdf_path)
            self.assertGreater(len(chunks), 0)

            pages = {c["page"] for c in chunks}
            self.assertEqual(pages, {1, 2, 3})
            self.assertEqual(chunks[0]["source"], "demo_sop.pdf")
            self.assertEqual(chunks[0]["id"], 1)

    def test_empty_pdf_returns_empty_list(self):
        """测试2：空白页PDF（模拟纯扫描无文字页）不应崩溃，应返回空列表"""
        with tempfile.TemporaryDirectory() as tmp_dir:
            empty_pdf = os.path.join(tmp_dir, "empty.pdf")
            doc = pymupdf.open()
            doc.new_page()
            doc.save(empty_pdf)
            doc.close()

            chunks = extract_pdf_chunks(empty_pdf)
            self.assertEqual(chunks, [])


if __name__ == "__main__":
    unittest.main()