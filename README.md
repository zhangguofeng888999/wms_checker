# WMS Checker —— 企业级智能仓储入库核对与制度问答系统 (v6.0)

[![WMS Checker CI](https://github.com/zhangguofeng888999/wms_checker/actions/workflows/ci.yml/badge.svg)](https://github.com/zhangguofeng888999/wms_checker/actions/workflows/ci.yml)

基于 **Python + FastAPI + SQLite + 原生 HTTP/SSE（零重型 Agent/RAG 框架黑盒）** 构建的 B 端仓储辅助系统。  
核心设计原则：**确定性算账交给 Python 代码（零幻觉、0 成本），自然语言理解与制度检索交给大模型（双保险防编造）**。

---

## 1. 系统整体架构

```mermaid
flowchart LR
    subgraph 本地确定性算账层
        CSV["inbound.csv"] --> CHK["check_inbound.py<br/>规则查错与汇总"]
        CHK --> DB["SQLite (wms.db)<br/>历史异常留痕"]
    end

    subgraph 零框架混合检索RAG层
        PDF["多页制度 PDF"] --> PARSE["pdf_parser.py (PyMuPDF)<br/>自然段切块 + 页码元数据"]
        PARSE --> IDX["rag_index.py<br/>离线向量索引 sop_index.json"]
        IDX --> HYB["hybrid_search.py<br/>向量 + 零依赖 BM25 + RRF 融合"]
        HYB --> QA["rag_qa.py / rag_stream.py<br/>向量门禁拦截 + 页码溯源 + SSE 流式"]
    end

    subgraph 智能体与服务层
        DB --> AGT["wms_agent.py<br/>Function Calling 多轮工具调度"]
        QA --> AGT
        MEM["chat_memory.py<br/>多会话隔离滑动窗口记忆"] -.-> API
        AGT --> API["api_server.py (FastAPI)<br/>5 个 HTTP/SSE 接口 + 503 兜底"]
    end

    subgraph 工程交付与质量护栏
        TEST["18 条 0 Token 离线单测"] --> CI["GitHub Actions (Python 3.12)"]
        DOCKER["Dockerfile 分层构建"] --> CI
    end
```

---

## 2. 核心工程特性

- **确定性核对与 AI 解耦**：`check_inbound.py` 负责 SKU 去重、数值边界校验与异常归档；`main.py` 支持 `--no-ai` 离线降级，断网仍可完成核对与导出。
- **多页 PDF 页码溯源 + 混合检索 RAG**：
  - `pdf_parser.py` 使用 `PyMuPDF` 解析多页中文 PDF，按自然段切分并保留 `source` 与 `page` 元数据；
  - `bm25_search.py` + `hybrid_search.py` 零第三方依赖手写中文分词/BM25 与 RRF（倒数排名融合），兼顾“语义泛化”与“货号/条文号精确匹配”；
  - 明确拆分**排序分（RRF）**与**门禁分（向量相似度 `min_score=0.30`）**，防止库外问题胡编，回答强制附带 `[来源: 文件名 第X页 (#id)]`。
- **生产级交互能力**：
  - `rag_stream.py` 与 `POST /ask-sop/stream` 基于原生 `requests(stream=True)` + `yield` + FastAPI `StreamingResponse` 实现 SSE 打字机流式吐字与流内异常兜底；
  - `chat_memory.py` 实现按 `session_id` 隔离的滑动窗口对话记忆，控制多轮上下文 Token 上限。
- **多工具自主决策 Agent**：`wms_agent.py` 基于原生 OpenAI Function Calling 协议自主串联 SQLite 查库与 SOP 制度检索，内置 `max_steps` 防死循环保险丝。
- **自动化测试与容器化 CI**：18 条离线 `unittest` + `unittest.mock.patch`（0 Token、0.2 秒全量回归），接入 `Dockerfile`（`python:3.12-slim` 分层缓存）与 GitHub Actions 云端自动测试和镜像构建验证。

---

## 3. 真实排错与量化优化记录

| 问题现象 | 定位根因 | 修复方案与实测效果 |
| --- | --- | --- |
| Agent 把数据库流水号 `#4` 误读为“出错 4 次” | 工具返回裸元组 `(4, "A001", ...)` 缺乏字段语义，诱导模型误判与冗余追问 | 改为带 `total_error_count` 与具名字段的自解释 JSON 字典；推理轮次 **`3 → 2`**，单次 Token **`1735 → 1161`（-33%）** |
| 普通格式错误被幻觉误答为“2 小时整改” | 80 字机械定长切块把条文名称与“24 小时”截断到不同块中 | 改为按自然段语义切块并调整 `top_k=3` 重建索引，实测准确区分 2 小时与 24 小时条款 |
| 接入混合检索后所有正常问题均被拦截 | 错误用 RRF 排序分（两路第一最高仅 `0.0328`）对比 `0.30` 阈值 | 拆分返回值，RRF 仅用于排序，门禁改用 `best_vec_score`，正常题通过、库外题拦截 |
| 本机全绿但 GitHub Actions CI 报 `NameError` | 本机 Python 3.14 延迟求值注解 + `# noqa: F821` 掩盖了类定义顺序错误，在 Python 3.12 立即崩溃 | 将 `AskRequest` / `AgentRequest` 统一移至路由上方并移除 `# noqa`，CI 18 条测试与镜像构建全绿 |

---

## 4. API 接口清单（默认端口 `8001`）

| 方法与路径 | 功能说明 |
| --- | --- |
| `GET /health` | 服务探活健康检查 |
| `GET /errors?supplier=...` | 按供应商从 SQLite 查询历史入库异常 |
| `POST /ask-sop` | 混合检索 RAG 制度问答（带页码溯源与 `503` 断网兜底） |
| `POST /ask-sop/stream` | SSE 打字机流式制度问答（`text/event-stream`） |
| `POST /agent` | 多工具智能仓储决策 Agent（SQLite + SOP 联合推理） |

---

## 5. 快速运行与测试

### 5.1 本地配置与离线测试（0 Token）
```bash
pip install -r requirements.txt
python -m unittest discover -v
```

### 5.2 构建制度索引并启动 API 服务
1. 复制 `.env.example` 为 `.env` 并填入自己的 `OPENAI_API_KEY`（国内环境可按需配置 `HTTP_PROXY`）。
2. 生成示例多页制度 PDF 并建立本地向量索引（`sop_index.json` 已被 `.gitignore` 忽略，首次运行需先生成）：
```bash
python pdf_parser.py
python rag_index.py
uvicorn api_server:app --host 0.0.0.0 --port 8001
```
启动后访问 `http://127.0.0.1:8001/docs` 查看交互式接口文档。

### 5.3 Docker 容器打包与运行
```bash
docker build -t wms-checker .
docker run --rm -p 8001:8001 --env-file .env wms-checker
```
> 注：容器镜像不含 `.env` 与 `sop_index.json`；调用 `/ask-sop` 前需确保已生成并挂载或内置 `sop_index.json`。