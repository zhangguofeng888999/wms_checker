# db_utils.py —— SQLite 仓储入库异常历史账本工具
import json
import sqlite3


def init_db(db_path="wms.db"):
    """初始化数据库：如果 inbound_errors 表不存在则自动创建"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS inbound_errors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT NOT NULL,
            name TEXT NOT NULL,
            reason TEXT NOT NULL,
            supplier TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def save_errors_to_db(errors, db_path="wms.db"):
    """将异常记录列表批量写入数据库（此处故意埋了 1 处暗坑：运行不报错但数据会蒸发！）"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    for err in errors:
        # 使用 ? 占位符传参，防止 SQL 注入
        cursor.execute(
            "INSERT INTO inbound_errors (sku, name, reason, supplier) VALUES (?, ?, ?, ?)",
            (err["sku"], err["name"], err["reason"], err["supplier"]),
        )
    # 思考：写完数据后、关闭连接前，漏掉了哪一句“盖公章正式入账”的关键代码？
    conn.commit()
    conn.close()


def query_errors_by_supplier(supplier, db_path="wms.db"):
    """按供应商名称查询所有历史异常记录"""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, sku, name, reason, created_at FROM inbound_errors WHERE supplier = ? ORDER BY id DESC",
        (supplier,),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


if __name__ == "__main__":
    init_db()
    with open("error_report.json", mode="r", encoding="utf-8") as f:
        errors = json.load(f)

    save_errors_to_db(errors)
    print(f"已尝试写入 {len(errors)} 条异常记录到 wms.db\n")

    target = "华东包装"
    history = query_errors_by_supplier(target)
    print(f"查询供应商【{target}】的历史异常（共 {len(history)} 条）：")
    for row in history:
        print(f"  流水号#{row[0]} | 货号:{row[1]} | 品名:{row[2]} | 原因:{row[3]} | 时间:{row[4]}")