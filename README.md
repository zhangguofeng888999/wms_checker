# wms_checker — 仓储入库单自动核对与 AI 异常催办工具 (v5.0)

## 项目定位
面向一线仓储入库对账场景的轻量级自动化 CLI 工具，遵循 **“确定性 Python 精准算账 + 大模型按规范生成文本/JSON”** 的解耦架构：

1. **核心核对引擎（`check_inbound.py`）**：读取入库 CSV 账表，完成重复 SKU 拦截（`O(1)` 集合去重）、非法数值与负数/零值容错、按供应商统计合法件数与总金额，输出结构化异常报告 `error_report.json`。
2. **统一命令行入口（`main.py`）**：基于标准库 `argparse` 串联全流程，支持自定义 `--input` / `--errors` / `--output` 路径、文件存在性前置防御，以及 `--no-ai` 断网/省钱降级模式。
3. **双模式 AI 协同输出**：
   - `generate_notice.py`：原生 HTTP POST 调用 OpenAI 兼容接口（`gpt-4o-mini`），按供应商分组生成中文《入库异常整改催办单》（Markdown）。
   - `generate_structured_plan.py`：开启 JSON Mode（`response_format: json_object`）+ Python 必填字段校验，输出机器可直接对接 ERP/工单系统的 `action_plan.json`。
4. **工程规范与自动化测试**：公共配置模块 `env_utils.py` 实现密钥与可选代理配置分离（零硬编码）；`test_check_inbound.py` 覆盖 5 类核心业务边界单元测试。

## 快速开始

### 1. 创建虚拟环境并安装依赖
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
```

### 2. 配置环境变量
复制 `.env.example` 为 `.env`，填入你的 `OPENAI_API_KEY`（如需代理可取消 `HTTP_PROXY` 注释）。

### 3. 运行一键全流程
```powershell
# 查看命令行参数说明
.\.venv\Scripts\python.exe main.py --help

# 完整流程：核对 CSV + AI 生成催办单
.\.venv\Scripts\python.exe main.py --input inbound.csv

# 断网/省钱降级模式：仅精准算账，不调用大模型
.\.venv\Scripts\python.exe main.py --input inbound.csv --no-ai

# 生成机器可解析的结构化 JSON 整改工单
.\.venv\Scripts\python.exe generate_structured_plan.py
```

### 4. 运行自动化单元测试
```powershell
.\.venv\Scripts\python.exe -m unittest -v test_check_inbound.py
```
---

## 模块二：仓储 SOP 制度 RAG 智能问答原型（v3.0 新增，纯原生 Python 零框架）

不依赖黑盒封装框架，完整实现企业级 RAG 四大核心链路与量化评测：
1. **文档切块（`rag_chunker.py`）**：滑动窗口切分 `wms_sop.txt`，保留字符重叠（Overlap）防止跨边界条款语义断裂。
2. **离线向量化建库（`rag_index.py`）**：原生 HTTP 调用 `text-embedding-3-small` 将文本转为 1536 维向量，落盘 `sop_index.json`（Index Once, Query Many）。
3. **余弦相似度检索（`rag_search.py`）**：纯标准库 `math` 手写余弦相似度，实现跨字面口语语义检索（Top-K）。
4. **双保险防幻觉问答（`rag_qa.py`）**：粗排相似度阈值拦截（`min_score=0.30`）+ 受控开卷 Prompt（强制标注引用块编号 `[#id]`，库外问题拒答）。
5. **自动化检索评测（`eval_rag.py`）**：自建 6 题 Mini-Eval 评测集量化评估检索效果——实测库内 `Hit@2 = 4/4 (100.0%)`；针对粗排分数重叠（库内最低 `0.3791` vs 伪装库外题 `0.4135`），采用 `0.30` 阈值零误杀 + Prompt 二次拒答兜底。

### 运行 RAG 问答与评测
```powershell
# 1. 构建本地向量索引（离线执行一次即可）
.\.venv\Scripts\python.exe rag_index.py

# 2. 命令行咨询仓库 SOP 制度（带引用出处与防幻觉拒答）
.\.venv\Scripts\python.exe rag_qa.py "东西摔坏赔800块找谁批？"
.\.venv\Scripts\python.exe rag_qa.py "仓库保安夜班餐补多少钱？"

# 3. 运行 RAG 检索自动化评测
.\.venv\Scripts\python.exe eval_rag.py
```
---

## 模块三：SQLite 历史账本与 FastAPI 后端服务（v4.0 新增）

将单机脚本升级为可被前端/第三方系统并发调用的标准 B 端 HTTP 服务：
1. **SQLite 持久化（`db_utils.py`）**：建表 `inbound_errors` 永久归档历史入库异常（含自增主键与 UTC 时间戳），全链路采用 `?` 占位符防 SQL 注入。
2. **FastAPI 后端服务（`api_server.py`）**：
   - `GET /health`：服务探活接口；
   - `GET /errors?supplier=...`：按供应商实时查询历史入库异常；
   - `POST /ask-sop`：基于 `Pydantic BaseModel` 做入参边界校验（如 `top_k` 限制 `1~5`），在线调用原生 RAG 引擎返回带引用出处的结构化 JSON。
3. **自动化测试套件（`test_check_inbound.py` + `test_api.py`）**：基于 `unittest` 与 FastAPI `TestClient`，0.2 秒离线全检 8 条核心业务与接口用例（含 `422` 越界拦截校验）。

### 启动后端服务与全量测试
```powershell
# 1. 初始化 SQLite 历史账本
.\.venv\Scripts\python.exe db_utils.py

# 2. 启动 FastAPI 本地服务（避开 8000 端口冲突，访问 http://127.0.0.1:8001/docs 调试）
.\.venv\Scripts\uvicorn.exe api_server:app --reload --port 8001

# 3. 一键运行全仓库全部 8 条离线自动化测试
.\.venv\Scripts\python.exe -m unittest discover -v
```
---

## 模块四：零框架双工具多轮自主决策 Agent（v5.0 新增）

基于原生 OpenAI `tools`（Function Calling）协议手写多轮决策循环（零 LangChain 黑盒）：
1. **双工具协同（`wms_agent.py`）**：同时注册 `query_supplier_errors`（查 SQLite 实时错账）与 `search_wms_sop`（查零框架 SOP 向量库），支持单轮并行调多工具、多轮自主思考与 `max_steps=5` 防死循环保险丝。
2. **真实工程调优实证**：将工具返回值由裸元组重构为带 `total_error_count` 与 `record_id` 的自解释字典，根治了小模型将数据库 ID 误读为异常次数的幻觉，同时将复合问答思考轮次从 3 轮降至 2 轮、Token 消耗由 `1735` 降至 `1161`（降本 33%）。
3. **对外服务化**：通过 FastAPI 暴露 `POST /agent` 接口（含 `Pydantic` 边界校验与 `tool_trace` 调用轨迹透出），并补齐离线 `422` 接口回归测试（共 11 条离线自动化测试（含 Mock 替身与 503 断网兜底

### 运行双工具 Agent
```powershell
# 命令行直接测试复合业务提问
.\.venv\Scripts\python.exe wms_agent.py

# 或启动 FastAPI 后访问 http://127.0.0.1:8001/docs 调试 POST /agent
.\.venv\Scripts\uvicorn.exe api_server:app --reload --port 8001
```