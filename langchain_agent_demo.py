from langchain.agents import create_agent
from langchain_core.tools import tool
from langchain_deepseek import ChatDeepSeek
from tools import get_ticket,search_doc
from uuid import uuid4
import sqlite3
import atexit
from langgraph.checkpoint.sqlite import SqliteSaver
from pathlib import Path
from langchain_core.runnables import RunnableConfig

@tool
def lookup_ticket(ticket_id:str)->dict:
    """根据工单标号查询工单标题"""
    print("执行工单查询，工单编号：",ticket_id)
    return get_ticket(ticket_id)
@tool
def lookup_doc(query:str)->list:
    """根据故障描述搜索排障文档"""
    print("执行文档搜索，搜索词：",query)
    return search_doc(query.strip())

model = ChatDeepSeek(
    model="deepseek-flash",
    max_tokens=512,
    timeout=60,
    max_retries=0,
    extra_body={"thinking": {"type": "disabled"}}
)
db_path=Path(__file__).parent.resolve().parent / "chat_history"
conn=sqlite3.connect(
    db_path,
    check_same_thread=False
)
atexit.register(conn.close)
memory=SqliteSaver(conn)

agent=create_agent(
    model=model,
    tools=[lookup_ticket,lookup_doc],
    checkpointer=memory,
    system_prompt=(
        "你是工单排障助手。"
        "工单信息必须以工具查询结果为准。"
        "根据工单排障时，先查询工单，再根据实际故障搜索文档。"
        "工单不存在时，明确告知，不要猜测故障或继续搜索文档。"
        "排障建议以检索到的文档为依据，并给出文档编号。"
        "没有找到文档时明确说明，不要编造。"
    )
)
def askagent(question:str,session_id:str)->str:
    run_config=RunnableConfig(
        configurable={"thread_id":session_id},
        recursion_limit=20
    )
    result=agent.invoke(
        {
            "messages":[
                {"role":"user","content":question}
            ]
        },
        config=run_config
    )
    answer=result["messages"][-1].content
    if not answer.strip() or not isinstance(answer,str):
        raise ValueError("模型未返回有效文字问答")

    return answer

def main():
    thread_id=str(uuid4())
    print("当前会话编号：", thread_id)
    while True:
        question=input("\n请输入问题，/new 新建会话，/exit 退出：\n").strip()
        if not question:
            print("问题不能为空")
            continue
        if question=="exit":
            print("已退出")
            break
        if question=="new":
            thread_id=str(uuid4())
            print("已新建会话，编号：", thread_id)
            continue
        answer=askagent(question,thread_id)
        print("/n助手：",answer)
if __name__=="__main__":
    main()