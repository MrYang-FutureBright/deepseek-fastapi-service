from fastapi import FastAPI,HTTPException
from pydantic import BaseModel
import logging
import time
from pathlib import Path
from fastapi.responses import FileResponse
from langchain_agent_demo import askagent,get_history
from uuid import uuid4


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s"
)
logger=logging.getLogger(__name__)
app=FastAPI()
class Question(BaseModel):
    question: str
    session_id: str | None = None



@app.get("/ui", include_in_schema=False)
def chat_ui():
    html_path = Path(__file__).resolve().parent / "static" / "index.html"
    return FileResponse(html_path)

@app.get("/health")
def health():
    return {"status":"OK"}

@app.get("/history/{session_id}")
def read_history(session_id: str):
    session_id=session_id.strip()
    if not session_id:
        raise HTTPException(
            status_code=400,
            detail="会话编号不能为空"
        )
    history=get_history(session_id)
    return {
        "session_id": session_id,
        "messages": history
    }

@app.post("/chat")
def chat(data: Question):
    start=time.perf_counter()

    question=data.question.strip()
    session_id=data.session_id
    if not question:
        raise HTTPException(
            status_code=400,
            detail="问题不能为空"
        )
    if data.session_id is None:
        session_id=str(uuid4())
    else:
        session_id=data.session_id.strip()
        if not session_id:
            raise HTTPException(
                status_code=400,
                detail="会话编号不能为空"
            )
    try:
        answer=askagent(question,session_id)
    except HTTPException as e:
        elapsed=time.perf_counter()-start
        logger.error(
            "Agent 调用失败 session_id=%s status=%s "
            "detail=%s elapsed=%.3fs",
            session_id,
            e.status_code,
            e.detail,
            elapsed
        )
        raise
    except Exception as e:
        elapsed = time.perf_counter() - start
        logger.exception(
            "Agent 执行异常 session_id=%s elapsed=%.3fs",
            session_id,
            elapsed
        )
        raise HTTPException(
            status_code=500,
            detail="Agent 执行失败，请查看服务端日志"
        ) from e

    elapsed = time.perf_counter() - start
    logger.info(
        "Agent 返回答案 session_id=%s elapsed=%.3fs",
        session_id,
        elapsed
    )

    return {
        "session_id": session_id,
        "answer": answer
    }