from langchain_agent_demo import agent
from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage,AIMessage
session_id=input("会话编号").strip()

config=RunnableConfig(
    configurable={"thread_id":session_id},
)

snapshot=agent.get_state(config)
messages=snapshot.values.get("messages",[])
history=[]
for message in messages:
    if isinstance(message,HumanMessage):
        role="user"
    elif isinstance(message,AIMessage) and not message.tool_calls:
        role="assistant"
for item in history:
    print(item)
print("过滤前的消息数量",len(messages))

for message in messages:
    print(type(message).__name__)
print("过滤后的信息数量",len(history))
