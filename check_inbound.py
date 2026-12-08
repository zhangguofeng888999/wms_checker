import csv
import json


def check_item(item, seen_skus):
    """函数1（顶格独立）：校验单件商品（含重复SKU检查），返回 (状态, 数量, 金额或错误原因)"""
    sku = item["sku"]
    if sku in seen_skus:
        return "error", 0, f"SKU 重复：{sku}"
    seen_skus.add(sku)

    try:
        qty = int(item["qty"])
        price = float(item["unit_price"])
    except ValueError:
        return "error", 0, "数量或单价不是有效数字"

    if qty <= 0 or price <= 0:
        return "error", 0, f"数值必须大于0（数量={qty}, 单价={price}）"

    return "ok", qty, qty * price


def process_inbound(csv_path):
    """函数2（顶格独立）：读取入库表，统计总金额、供应商件数与异常列表"""
    total_value = 0
    supplier_qty = {}
    errors = []
    seen_skus = set()

    with open(csv_path, mode="r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for item in reader:
            status, qty, info = check_item(item, seen_skus)
            if status == "ok":
                total_value += info
                supplier = item["supplier"]
                supplier_qty[supplier] = supplier_qty.get(supplier, 0) + qty
            else:
                errors.append({
                    "sku": item["sku"],
                    "name": item["name"],
                    "reason": info,
                    "supplier": item["supplier"],
                })

    return total_value, supplier_qty, errors


def save_error_report(errors, json_path):
    """函数3（顶格独立）：将异常记录写入中文 JSON 报告"""
    with open(json_path, mode="w", encoding="utf-8") as f:
        json.dump(errors, f, ensure_ascii=False, indent=2)


def check_inbound_csv(csv_path, error_json_path):
    """总指挥函数（对外暴露给 main.py 调用）：串起上面 3 个函数，并返回异常条数"""
    total_value, supplier_qty, errors = process_inbound(csv_path)
    # 对比点1：这里必须传 2 个参数（数据 errors + 保存路径 error_json_path）
    save_error_report(errors, error_json_path)

    print(f"合法商品总金额：{total_value} 元")
    print("各供应商合法入库件数：")
    for supplier, qty in supplier_qty.items():
        print(f"  - {supplier}：{qty} 件")
    # 对比点2：打印文案用变量 {error_json_path}，不再写死文件名
    print(f"异常记录共 {len(errors)} 条，已写入 {error_json_path}")
    # 对比点3：把异常条数交差返回给 main.py，由 main.py 决定要不要调大模型
    return len(errors)


# 本人启动门禁：只有直接运行 check_inbound.py 才执行；被 main.py 导入时不乱跑
if __name__ == "__main__":
    check_inbound_csv("inbound.csv", "error_report.json")