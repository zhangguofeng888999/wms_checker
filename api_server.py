# api_server.py —— 仓储智能助手 FastAPI 后端服务
from fastapi import FastAPI, HTTPException
from db_utils import init_db, query_errors_by_supplier
from pydantic import BaseModel, Field
from rag_qa import ask_sop
from wms_agent import run_wms_agent
import json
from fastapi.responses import StreamingResponse
from rag_stream import ask_sop_stream

# 启动前确保数据库表已存在
init_db()

# 创建 FastAPI 应用实例
app = FastAPI(
    title="WMS 智能仓储助手 API",
    description="提供入库异常历史查询与 SOP 制度 RAG 问答接口",
    version="1.0.0",
)


@app.get("/health", summary="服务健康检查")
def health_check():
    """最基础的探活接口，用来确认后端服务是否正常运行"""
    return {"status": "ok", "service": "wms_checker"}


@app.get("/errors", summary="按供应商查询历史入库异常")
def get_supplier_errors(supplier: str):
    """接收 URL 查询参数 supplier，从 SQLite 返回该供应商所有历史异常"""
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
class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, description="要咨询的仓储 SOP 制度问题")
    top_k: int = Field(default=2, ge=1, le=5, description="检索返回的最相关制度条数")
    min_score: float = Field(default=0.30, ge=0.0, le=1.0, description="粗排相似度最低拦截阈值")


@app.post("/ask-sop", summary="在线咨询仓储 SOP 制度（RAG 问答）")
def ask_sop_api(req: AskRequest):
    """接收 JSON 问题，调用原生 RAG 引擎返回带引用出处的结构化答案"""
    try:
        return ask_sop(req.question, top_k=req.top_k, min_score=req.min_score)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"外部 AI 服务暂时不可用：{e}")


@app.post("/agent", summary="智能仓储决策 Agent（自主调用数据库 + SOP 知识库）")
def agent_api(req: AgentRequest):  # noqa: F821
    """接收复合业务问题，由大模型自主决策调度 SQLite 与 RAG 工具并返回决策汇报"""
    try:
        return run_wms_agent(req.question, max_steps=req.max_steps)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"外部 AI 服务暂时不可用：{e}")
@app.post("/ask-sop/stream", summary="流式查询仓储制度（SSE 打字机输出）")
def ask_sop_stream_endpoint(req: AskRequest):
    def event_generator():
        try:
            for piece in ask_sop_stream(req.question, top_k=req.top_k, min_score=req.min_score):
                yield f"data: {json.dumps({'chunk': piece}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': f'上游 AI 服务暂不可用：{e}'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )
    return StreamingResponse(event_generator(), media_type="text/event-stream")