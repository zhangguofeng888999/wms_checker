# pdf_parser.py —— 企业级 PDF 按页解析与带元数据切块器（内含 1 处真实暗坑，请找出并修复）
import os
import pymupdf as fitz  # PyMuPDF 库，企业级 PDF 解析常用工具


def create_sample_sop_pdf(pdf_path):
    """生成一份 3 页的真实中文仓储制度 PDF（用于本地实战测试）"""
    pages_content = [
        "第1章 入库核验规范\n第1条：所有到货必须核对 SKU、数量与单价，严禁负数或非数字入账。\n第2条：发现重复 SKU 属于高优先级异常，必须在 2 小时内联系供应商核对装箱单。",
        "第2章 货损与审批规范\n第3条：单次货损金额超过 500 元时，必须由仓库主管与采购经理双签审批后方可放行。\n第4条：普通格式错误（如单价填错），供应商须在 24 小时内整改并补发单据。",
        "第3章 供应商绩效考核\n第5条：同一供应商单月累计发生 3 次及以上入库异常，将自动列入重点抽检名单。\n第6条：年度连续零异常的优质供应商，优先享受月结账期缩短 7 天的激励政策。",
    ]
    doc = fitz.open()  # noqa: F821
    for text in pages_content:
        page = doc.new_page()
        rect = fitz.Rect(50, 50, 545, 780)
        page.insert_textbox(rect, text, fontname="china-s", fontsize=12)
    doc.save(pdf_path)
    doc.close()


def extract_pdf_chunks(pdf_path, chunk_size=80, overlap=15):
    """按页解析 PDF，并切出自带文件名和页码（Metadata）的文本块"""
    filename = os.path.basename(pdf_path)
    doc = fitz.open(pdf_path)
    chunk_id = 1
    chunks = []
    for page_idx, page in enumerate(doc):
        
        page_num = page_idx + 1  # 人类习惯页码从 1 开始
        text = page.get_text("text").strip()
        if not text:
            continue

        start = 0
        while start < len(text):
            end = start + chunk_size
            piece = text[start:end].strip()
            if piece:
                chunks.append({
                    "id": chunk_id,
                    "source": filename,
                    "page": page_num,
                    "text": piece,
                })
                chunk_id += 1
            if end >= len(text):
                break
            start = end - overlap

    doc.close()
    return chunks


if __name__ == "__main__":
    pdf_file = "wms_sop_v2.pdf"
    create_sample_sop_pdf(pdf_file)
    result_chunks = extract_pdf_chunks(pdf_file)
    print(f"解析完成，共切出 {len(result_chunks)} 个带页码元数据的数据块：")
    for item in result_chunks:
        print(f"  [#{item['id']} | 来源:{item['source']} | 第{item['page']}页] {item['text'][:35]}...")