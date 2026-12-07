
# wms_checker — 仓储入库单自动核对与 AI 异常催办工具

## 项目定位
面向一线仓储入库对账场景的轻量级自动化工具，遵循 **“确定性代码精准算账 + 大模型按规范写人话”** 的分工架构：
1. `check_inbound.py`：读取入库 CSV 账表，完成重复 SKU 拦截（`O(1)` 集合去重）、非法数值容错、按供应商统计合法件数与总金额，输出结构化异常报告 `error_report.json`。
2. `generate_notice.py`：读取异常报告，通过原生 HTTP POST 协议调用 OpenAI 兼容接口（`gpt-4o-mini`），按供应商分组生成中文《入库异常整改催办单》（`urgent_notice.md`），附带网络异常兜底与 token 消耗日志。

## 快速运行
1. 创建独立虚拟环境并按配料表安装依赖：
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
2.复制 .env.example 为 .env，填入你自己的 API Key 与接口配置。
3.依次运行算账核对与催办单生成：
powershell
.\.venv\Scripts\python.exe check_inbound.py
.\.venv\Scripts\python.exe generate_notice.py