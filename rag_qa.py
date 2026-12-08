# rag_qa.py —— RAG 第四齿轮：带引用出处与防幻觉拒答的仓储 SOP 智能问答助手
import argparse
import requests
from env_utils import load_env, get_proxies
from rag_search import search_sop


def ask_sop(question, top_k=2, min_score=0.25):
    """检索最相关的 SOP 片段，结合双保险防幻觉机制生成带出处的回答"""
    hits, embed_tokens = search_sop(question, top_k=top_k)

    best_score = hits[0][0]
    # 第一道防线：最高相似度低于阈值时，直接拦截拒答、不花钱调聊天模型（此处有 1 处暗坑，请修复）
    if best_score <= min_score:
        print(f"【系统拦截】最高相似度仅 {best_score:.4f}（低于阈值 {min_score}），当前 SOP 制度库未收录相关内容。")
        return

    # 拼装带编号的“开卷考试参考资料”
    context_parts = []
    for score, rec in hits:
        context_parts.append(f"[#{rec['id']}｜相似度 {score:.4f}]\n{rec['text']}")
    context_text = "\n\n".join(context_parts)

    config = load_env()
    url = f"{config['OPENAI_BASE_URL']}/chat/completions"
    headers = {
        "Authorization": f"Bearer {config['OPENAI_API_KEY']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config["OPENAI_MODEL"],
        "temperature": 0.1,
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是严谨的企业仓储制度问答助手。请严格遵守以下规则：\n"
                    "1. 只能根据下方提供的【参考制度原文】回答问题，严禁编造任何未提及的金额、岗位或时效；\n"
                    "2. 回答末尾必须注明引用来源块编号（例如：引用来源：[#3]）；\n"
                    "3. 如果参考原文无法回答用户问题，必须明确回复：'当前 SOP 制度库未收录该问题的明确规定。'"
                ),
            },
            {
                "role": "user",
                "content": f"【参考制度原文】\n{context_text}\n\n【员工提问】\n{question}",
            },
        ],
    }

    try:
        resp = requests.post(
            url, headers=headers, json=payload, proxies=get_proxies(config), timeout=30
        )
        data = resp.json()
    except requests.exceptions.RequestException as e:
        print(f"网络请求失败：{e}")
        return

    if resp.status_code != 200:
        print(f"接口返回异常（状态码 {resp.status_code}）：{data}")
        return

    answer = data["choices"][0]["message"]["content"]
    chat_tokens = data["usage"]["total_tokens"]

    print(f"【提问】{question}")
    print(f"【回答】\n{answer}\n")
    print(f"（本次检索消耗 {embed_tokens} tokens，问答生成消耗 {chat_tokens} tokens）")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="仓储 SOP 制度 RAG 智能问答助手")
    parser.add_argument("question", help="要咨询的仓储制度问题")
    args = parser.parse_args()
    ask_sop(args.question)