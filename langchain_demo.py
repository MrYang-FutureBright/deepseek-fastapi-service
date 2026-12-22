from langchain_deepseek import ChatDeepSeek
from langchain_core.tools import tool
from tools import get_ticket
from langchain_core.messages import BaseMessage

# 将已有的工单查询函数包装成 LangChain 工具
@tool
def lookup_ticket(ticket_id: str) -> dict:
    """根据工单编号查询工单标题、状态和处理进度，例如 T1001。"""
    return get_ticket(ticket_id)


model = ChatDeepSeek(
    model="deepseek-flash",
    max_tokens=512,
    timeout=60,
    max_retries=0,
    extra_body={"thinking": {"type": "disabled"}}
)

# 创建一个携带工具定义的模型调用对象
model_with_tools = model.bind_tools([lookup_ticket])

messages: list[dict[str, str] | BaseMessage] = [
    {
        "role": "system",
        "content": "你是工单助手。查询工单时必须使用工具，不要编造工单信息。"
    },
    {
        "role": "user",
        "content": "请查询 T1001，告诉我它的状态。"
    }
]

reply = model_with_tools.invoke(messages)
print("工具调用请求：", reply.tool_calls)

if reply.tool_calls:
    messages.append(reply)
    for tool_call in reply.tool_calls:
        if tool_call["name"]!="lookup_ticket":
            raise ValueError("请求了不支持的工具")
        tool_result=model_with_tools.invoke(tool_call)
        print("工具调用结果", tool_result)
        messages.append(tool_result)
    final_reply=model_with_tools.invoke(messages)
    print("最终回答：", final_reply.content)
else:
    print("最终回答",reply.content)

