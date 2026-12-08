# generate_structured_plan.py —— 开启 JSON Mode 让大模型输出机器可解析的结构化整改工单
import json
import requests
from env_utils import load_env, get_proxies


def validate_plan(plan):
    """用确定性 Python 代码校验大模型吐出的 JSON 是否缺少必填字段"""
    if "summary" not in plan or "actions" not in plan:
        raise ValueError("大模型返回的 JSON 缺少顶层必填字段 summary 或 actions")
    if not isinstance(plan["actions"], list):
        raise ValueError("actions 字段必须是列表")  # noqa: TRY004
    for item in plan["actions"]:
        for key in ("supplier", "priority", "skus", "action_required"):
            if key not in item:
                raise ValueError(f"单条整改项缺少必填字段：{key}")


def generate_action_plan(error_json_path, output_json_path):
    with open(error_json_path, mode="r", encoding="utf-8") as f:
        errors = json.load(f)

    if not errors:
        print("无异常记录，无需生成整改工单。")
        return

    config = load_env()
    url = f"{config['OPENAI_BASE_URL']}/chat/completions"
    headers = {
        "Authorization": f"Bearer {config['OPENAI_API_KEY']}",
        "Content-Type": "application/json",
    }
    errors_text = json.dumps(errors, ensure_ascii=False, indent=2)

    payload = {
        "model": config["OPENAI_MODEL"],
        "temperature": 0.1,
        # 强制锁死输出为合法 JSON（OpenAI 要求提示词中也必须提到 JSON）
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是仓储系统数据助手。请严格输出合法的 JSON 对象，不要包含任何额外解释。"
                    "JSON 结构必须包含两个键：\n"
                    '1. "summary": 字符串，一句话概括本次异常情况；\n'
                    '2. "actions": 列表，按供应商分组，每项必须包含四个键：'
                    '"supplier"(字符串)、"priority"("高"/"中"/"低")、'
                    '"skus"(异常货号字符串列表)、"action_required"(具体整改动作)。\n'
                    "严禁编造输入中不存在的供应商或货号。"
                ),
            },
            {
                "role": "user",
                "content": f"请根据以下入库异常记录，输出结构化 JSON 整改工单：\n\n{errors_text}",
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

    raw_text = data["choices"][0]["message"]["content"]

    # 第一道防线：把大模型返回的字符串解析成 Python 字典（此处有 1 处暗坑，请修复）
    try:
        plan = json.loads(raw_text)
    except json.JSONDecodeError as e:
        print(f"大模型返回的不是合法 JSON：{e}\n原始内容：{raw_text}")
        return

    # 第二道防线：校验必填字段是否齐全
    try:
        validate_plan(plan)
    except ValueError as e:
        print(f"JSON 业务字段校验失败：{e}")
        return

    with open(output_json_path, mode="w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    total_tokens = data["usage"]["total_tokens"]
    print(f"结构化整改工单已生成：{output_json_path}（共 {len(plan['actions'])} 家供应商，消耗 {total_tokens} tokens）")


if __name__ == "__main__":
    generate_action_plan("error_report.json", "action_plan.json")