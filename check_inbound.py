import csv
import json


def check_item(item, seen_skus):
    """函数1：校验单件商品（含重复SKU检查），返回 (状态, 数量, 金额或错误原因)"""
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
    """函数2：读取入库表，统计总金额、供应商件数与异常列表"""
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
    """函数3：将异常记录写入中文 JSON 报告"""
    with open(json_path, mode="w", encoding="utf-8") as f:
        json.dump(errors, f, ensure_ascii=False, indent=2)


total_value, supplier_qty, errors = process_inbound("inbound.csv")
save_error_report(errors, "error_report.json")

print(f"合法商品总金额：{total_value} 元")
print("各供应商合法入库件数：")
for supplier, qty in supplier_qty.items():
    print(f"  - {supplier}：{qty} 件")
print(f"异常记录共 {len(errors)} 条，已写入 error_report.json")