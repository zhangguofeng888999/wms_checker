# api_server.py —— WMS 智能仓储助手 FastAPI 后端服务主程序（兼容 Python 3.12 / 3.14）
import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from db_utils import init_db, query_errors_by_supplier
from rag_qa import ask_sop
from rag_stream import ask_sop_stream
from wms_agent import run_wms_agent

init_db()

app = FastAPI(
    title="WMS 智能仓储助手 API",
    description="提供入库异常历史查询、SOP 制度混合检索问答（含 SSE 流式输出）与多工具决策 Agent 接口",
    version="2.0.0",
)


# ==================== 请求参数模型（必须定义在路由函数上方） ====================


class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, description="要咨询的仓储 SOP 制度问题")
    top_k: int = Field(default=3, ge=1, le=5, description="检索返回的最相关制度条数")
    min_score: float = Field(default=0.30, ge=0.0, le=1.0, description="向量相似度最低拦截阈值")


class AgentRequest(BaseModel):
    question: str = Field(..., min_length=2, description="要咨询的复合仓储业务问题")
    max_steps: int = Field(default=5, ge=1, le=8, description="Agent 最大允许思考轮数（防死循环保险丝）")


# ==================== 业务路由接口 ====================


@app.get("/health", summary="服务健康检查")
def health_check():
    """探活接口，用于确认服务正常运行"""
    return {"status": "ok", "service": "wms_checker"}


@app.get("/errors", summary="按供应商查询历史入库异常")
def get_supplier_errors(supplier: str):
    """按供应商名称从 SQLite 查询所有历史入库异常记录"""
    rows = query_errors_by_supplier(supplier)
    items = []
    for row in rows:
        items.append({
            "id": row[0],
            "sku": row[1],
            "name": row[2],
            "reason": row[3],
            "created_at": row[4],
        })
    return {
        "supplier": supplier,
        "count": len(items),
        "items": items,
    }


@app.post("/ask-sop", summary="在线咨询仓储 SOP 制度（混合检索 RAG 问答）")
def ask_sop_api(req: AskRequest):
    """接收 JSON 问题，调用混合检索 RAG 引擎返回带 PDF 页码出处的答案"""
    try:
        return ask_sop(req.question, top_k=req.top_k, min_score=req.min_score)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"外部 AI 服务暂时不可用：{e}")


@app.post("/ask-sop/stream", summary="流式查询仓储制度（SSE 打字机输出）")
def ask_sop_stream_endpoint(req: AskRequest):
    """基于 SSE 协议逐字流式返回 RAG 回答，并在流内优雅兜底异常"""
    def event_generator():
        try:
            for piece in ask_sop_stream(req.question, top_k=req.top_k, min_score=req.min_score):
                yield f"data: {json.dumps({'chunk': piece}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': f'上游 AI 服务暂不可用：{e}'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/agent", summary="智能仓储决策 Agent（自主调用数据库 + SOP 知识库）")
def agent_api(req: AgentRequest):
    """接收复合业务问题，由大模型自主调度 SQLite 与 RAG 工具并返回决策汇报"""
    try:
        return run_wms_agent(req.question, max_steps=req.max_steps)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"外部 AI 服务暂时不可用：{e}")