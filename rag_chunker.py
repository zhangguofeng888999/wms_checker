# rag_chunker.py —— RAG 第一齿轮：带重叠窗口的文本切块器


def chunk_text(text, chunk_size=120, overlap=30):
    """将长文本按固定长度切块，相邻块保留 overlap 个字符重叠防止句子被剪断"""
    if overlap >= chunk_size:
        raise ValueError("重叠长度 overlap 必须小于切块长度 chunk_size，否则会死循环")

    chunks = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        # 下一块的起点应该怎么推进才能保留 overlap 个字重叠？（此处有 1 处暗坑，请修复）
        start += chunk_size - overlap

    return chunks


if __name__ == "__main__":
    with open("wms_sop.txt", mode="r", encoding="utf-8") as f:
        sop_text = f.read()

    result = chunk_text(sop_text, chunk_size=120, overlap=30)
    print(f"原文总字数：{len(sop_text)}，共切出 {len(result)} 块：\n")
    for idx, c in enumerate(result, start=1):
        print(f"--- 第 {idx} 块（{len(c)} 字）---")
        print(c)
        print()