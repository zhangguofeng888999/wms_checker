# agent_tool_demo.py —— 纯原生 OpenAI Tool Calling：给大模型装上查 SQLite 的第一只手
import json
import requests
from env_utils import load_env, get_proxies
from db_utils import query_errors_by_supplier

# 1. 贴在玻璃上的“工具菜单说明书”（告诉大模型我们有什么工具、需要传什么参数）
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "query_supplier_errors",
            "description": "按供应商名称查询 SQLite 数据库中该供应商的所有历史入库异常记录",
            "parameters": {
                "type": "object",
                "properties": {
                    "supplier": {
                        "type": "string",
                        "description": "供应商完整名称，例如：华东包装、晨光办公、得力文具",
                    }
                },
                "required": ["supplier"],
            },
        },
    }
]


def call_chat_api(messages, config, tools=None):
    """封装一次原生 OpenAI Chat 请求，支持可选携带 tools 工具菜单"""
    url = f"{config['OPENAI_BASE_URL']}/chat/completions"
    headers = {
        "Authorization": f"Bearer {config['OPENAI_API_KEY']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": config["OPENAI_MODEL"],
        "temperature": 0.1,
        "messages": messages,
    }
    if tools:
        payload["tools"] = tools

    resp = requests.post(
        url, headers=headers, json=payload, proxies=get_proxies(config), timeout=30
    )
    data = resp.json()
    if resp.status_code != 200:
        raise RuntimeError(f"大模型调用失败（状态码 {resp.status_code}）：{data}")
    return data["choices"][0]["message"], data["usage"]["total_tokens"]


def run_agent(question):
    config = load_env()
    messages = [
        {"role": "system", "content": "你是智能仓储助手。遇到需要查询具体供应商历史错账的问题，必须调用工具查询真实数据库，严禁编造。"},
        {"role": "user", "content": question},
    ]

    # 【第1棒】把问题和工具菜单一起发给大模型
    assistant_msg, tokens1 = call_chat_api(messages, config, tools=TOOLS)
    messages.append(assistant_msg)  # 必须把大模型的“申请单消息”原样追加进对话历史！

    # 判断大模型是“直接开口回答了”，还是“递出了工具调用申请单”
    tool_calls = assistant_msg.get("tool_calls")
    if not tool_calls:
        print(f"【大模型直接回答】\n{assistant_msg['content']}（消耗 {tokens1} tokens）")
        return

    # 【第2棒】Python 接过申请单，真去本地查 SQLite 数据库
    tool_call = tool_calls[0]
    func_name = tool_call["function"]["name"]
    # 下面这行故意埋了 1 处 99% 新手必踩的暗坑：arguments 其实是 JSON 字符串，不是字典！
    args = json.loads(tool_call["function"]["arguments"])
    print(f"【大模型请求调用工具】{func_name}，参数：{args}")

    if func_name == "query_supplier_errors":
        rows = query_errors_by_supplier(args["supplier"])
        tool_result = json.dumps(rows, ensure_ascii=False)
    else:
        tool_result = "未知工具"

    # 把查库结果贴上 "role": "tool" 和对应的申请单编号 tool_call_id 递回给大模型
    messages.append({
        "role": "tool",
        "tool_call_id": tool_call["id"],
        "content": tool_result,
    })

    # 【第3棒】再调一次大模型，让它结合真实查库结果汇报人话
    final_msg, tokens2 = call_chat_api(messages, config, tools=TOOLS)
    print(f"\n【Agent 最终汇报】\n{final_msg['content']}")
    print(f"\n（第1棒思考消耗 {tokens1} tokens，第3棒汇总消耗 {tokens2} tokens）")


if __name__ == "__main__":
    run_agent("帮我查一下华东包装历史上出过几次入库异常，具体都是什么货号和原因？")