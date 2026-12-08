# wms_checker — 仓储入库单自动核对与 AI 异常催办工具 (v3.0)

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