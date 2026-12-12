# rag_stream.py —— 基于原生 SSE 协议与 yield 的打字机流式问答模块（内含 1 处暗坑，请找出并修复）
import json
import requests
from env_utils import load_env, get_proxies
from hybrid_search import hybrid_search


def ask_sop_stream(question, top_k=3, min_score=0.30):
    """生成器函数：先混合检索+向量门禁，通过后逐字 yield 大模型的流式回答"""
    hits, best_vec_score, _ = hybrid_search(question, top_k=top_k)

    if not hits or best_vec_score < min_score:
        yield "当前制度库未收录相关规定，无法回答（已拦截，避免编造）。"
        return

    context_lines = []
    for _, item in hits:
        src = item.get("source", "未知文件")
        page = item.get("page", "?")
        tag = f"{src} 第{page}页 (#{item['id']})"
        context_lines.append(f"[来源: {tag}]\n{item['text']}")
    context_text = "\n\n".join(context_lines)

    config = load_env()
    proxies = get_proxies(config)
    url = f"{config['OPENAI_BASE_URL']}/chat/completions"
    headers = {
        "Authorization": f"Bearer {config['OPENAI_API_KEY']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config["OPENAI_MODEL"],
        "temperature": 0.1,
        "stream": True,  # 开启 SSE 流式传输
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是严谨的仓储制度问答助手。只能严格根据【参考制度条款】回答问题。"
                    "回答末尾必须用 [来源: 文件名 第X页 (#编号)] 标注出处。"
                    "如果条款里没有明确答案，直接回复“当前制度库未收录相关规定”，严禁编造。"
                ),
            },
            {
                "role": "user",
                "content": f"【参考制度条款】\n{context_text}\n\n【用户问题】\n{question}",
            },
        ],
    }

    # stream=True 告诉 requests：不要等全部下载完，收到一行就立刻读一行
    with requests.post(url, headers=headers, json=payload, proxies=proxies, timeout=30, stream=True) as resp:
        resp.raise_for_status()
        for raw_line in resp.iter_lines(decode_unicode=True):
            if not raw_line or not raw_line.startswith("data: "):
                continue
            data_str = raw_line[len("data: "):].strip()
            if data_str == "[DONE]":
                break
            chunk = json.loads(data_str)
            choices = chunk.get("choices") or []
            if not choices:
                continue
            delta_text = (choices[0].get("delta") or {}).get("content")
            if delta_text:
                yield delta_text


if __name__ == "__main__":
    question = "第5条重点抽检和第6条优质供应商激励分别怎么规定的？"
    print(f"问：{question}\n答：", end="", flush=True)
    for piece in ask_sop_stream(question):
        print(piece, end="", flush=True)
    print("\n\n=== 流式输出完毕 ===")