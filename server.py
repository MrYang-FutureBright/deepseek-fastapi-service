from fastapi import FastAPI,HTTPException
from pydantic import BaseModel
from chat import request_model
import logging
import time
from pathlib import Path
from fastapi.responses import FileResponse
from chat import ChatSession


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s"
)
logger=logging.getLogger(__name__)

app=FastAPI()
sessions={}
SYSTEM_PROMPT = (
    "你是工单排障助手。"
    "工单信息以工具查询结果为准，排障建议以检索到的文档为依据。"
    "区分已经确认的事实和可能的原因，不要编造。"
)

class Question(BaseModel):
    question: str
    session_id: str



@app.get("/ui", include_in_schema=False)
def chat_ui():
    html_path = Path(__file__).resolve().parent / "static" / "index.html"
    return FileResponse(html_path)

@app.get("/health")
def health():
    return {"status":"OK"}

@app.post("/chat")
def chat(data: Question):
    start=time.perf_counter()
    session_id=data.session_id.strip()
    question=data.question.strip()
    if not session_id:
        raise HTTPException(
            400,
            "会话编号不可为空"
        )
    if not question:
        raise HTTPException(
            400,
            "问题不能为空"
        )
    if session_id not in sessions:
        sessions[session_id]=ChatSession(SYSTEM_PROMPT)
    session=sessions[session_id]
    try:
        answer=session.ask(question)
    except HTTPException as e:
        elapsed=time.perf_counter()-start
        logger.error(
            "模型调用失败 session_id=%s detail=%s status=%s elapsed=%,3fs",
            session_id,
            e.detail,
            e.status_code,
            elapsed
        )
        raise
    elapsed=time.perf_counter()-start
    logger.info(
        "模型返回正确答案"
        "session_id=%s elapsed=%,3fs",
        session_id,
        elapsed
    )
    return {
        "session_id": session_id,
        "answer": answer
    }


