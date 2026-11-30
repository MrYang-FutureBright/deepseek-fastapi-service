import requests
import os
import logging
import json
from fastapi import HTTPException
from tools import get_ticket,search_doc

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s-%(levelname)s-%(name)s-%(message)s"
)

logger = logging.getLogger(__name__)

def send_model_requests(headers,payload):
    try:
        response=requests.post(
            url="https://api.deepseek.com/chat/completions",
            headers=headers,
            json=payload,
            timeout=60
        )
        response.raise_for_status()
    except requests.exceptions.Timeout as e:
        raise HTTPException(504, "等待 DeepSeek 响应超时，请稍后重试") from e
    except requests.exceptions.RequestException as e:
        raise HTTPException(502, "请求失败") from e

    try:
        message=response.json()["choices"][0]["message"]
    except (ValueError, KeyError, IndexError, TypeError) as e:
        raise HTTPException(502, "模型响应格式异常") from e
    if not isinstance(message, dict):
        raise HTTPException(502, "模型消息格式异常")
    return message


def request_model(messages):
    api_key = os.getenv("DEEPSEEK_API_KEY")

    if not api_key:
        logger.error(
            "DEEPSEEK_API_KEY not set, error_code=%s",
            503
        )
        raise HTTPException(
            status_code=503,
            detail="api异常"
        )
    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_ticket",
                "description": "根据工单编号查询工单状态和处理进度",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "ticket_id": {
                            "type": "string",
                            "description": "工单编号，例如 T1001"
                        }
                    },
                    "required": ["ticket_id"]
                }
            }
        },

        {
            "type": "function",
            "function": {
                "name": "search_doc",
                "description":"搜索排障文档。用户询问故障原因或处理方法时使用。",
                "parameters":{
                    "type": "object",
                    "properties":{
                        "query":{
                            "type":"string",
                            "description":"用户的排障问题，保留错误码和故障描述，例如：接口返回 504 怎么排查？"
                        }
                    },
                        "required":["query"]
                }
            }
        }
    ]

    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    payload = {
        "model": "deepseek-flash",
        "messages": messages,
        "stream": False,
        "max_tokens": 512,
        "thinking": {"type": "disabled"},
        "tools": tools,
        "tool_choice":"auto"
    }
    max_requests=4
    for round_no in range(1,max_requests+1):
        message=send_model_requests(headers,payload)
        tool_calls=message.get("tool_calls")
        #模型给出最后答案，问答结束
        if not tool_calls:
            answer=message.get("content")
            if not isinstance(answer, str):
                raise HTTPException(
                    502,
                    "上游响应无效"
                )
            return answer
        if round_no==max_requests:
            raise HTTPException(
                502,
                "已达到模型请求工具次数上限"
            )
        messages.append(message)
        for tool_call in tool_calls:
            try:
                call_id=tool_call["id"]
                function=tool_call["function"]
                function_name=function["name"]
                arguments=json.loads(function["arguments"])
            except (KeyError,TypeError,ValueError) as e:
                raise HTTPException(502,"模型返回的工具调用格式无效") from e

            if not isinstance(arguments, dict):
                raise HTTPException(502,"工具参数无效")
            if function_name=="get_ticket":
                ticket_id=arguments.get("ticket_id")
                if not isinstance(ticket_id, str) or not ticket_id.strip():
                    raise HTTPException(502,"工单编号必须为字符串")
                result=get_ticket(ticket_id.strip())

            elif function_name=="search_doc":
                query=arguments.get("query")
                if not isinstance(query, str) or not query.strip():
                    raise HTTPException(502,"搜索内容必须为非空字符串")
                result=search_doc(query.strip())
                logger.info("搜索词=%r，命中文档=%s", query, [doc["doc_id"] for doc in result])
            else:
                raise HTTPException(502,"不支持的工具")

            logger.info("第 %s 轮执行了工具 %s",round_no,function_name)
            messages.append(
                {
                    "role":"tool",
                    "tool_call_id": call_id,
                    "content":json.dumps(result,ensure_ascii=False)

                }
            )

class ChatSession:
    def __init__(self, system_prompt):
        self.messages = [
            {"role": "system", "content": system_prompt}
        ]

    def ask(self, question):
        pending = self.messages + [
            {"role": "user", "content": question}
        ]

        answer = request_model(pending)

        if answer is None:
            raise HTTPException(
                status_code=502,
                detail="返回无效值"
            )

        self.messages = pending + [
            {"role": "assistant", "content": answer}
        ]

        return answer

    def clear_history(self):
        del self.messages[1:]


def main():
    s1 = ChatSession(
        "你是工单排障助手。"
    "工单状态和故障信息以 get_ticket 的返回结果为准。"
    "排障文档和建议以 search_doc 的返回结果为准。"
    "明确区分已经确认的事实、可能的原因和建议的排查步骤。"
    "不要把文档中列出的可能原因说成本次故障的确定原因。"
    "没有依据时，不要使用高频、常见、一定等判断。"
    "未找到工单或文档时，明确说明，不要编造。"
    )

    while True:
        question = input(
            "\n请输入问题 输入 /exit 退出，输入 /clear 清空历史\n"
        ).strip()

        if not question:
            print("问题不能为空")
            continue

        if question == "/exit":
            print("已退出大模型")
            break

        elif question == "/clear":
            s1.clear_history()
            print("已清除历史聊天")

        else:
            try:
                answer = s1.ask(question)

            except HTTPException as e:
                print(f"错误 {e.status_code}：{e.detail}")

            else:
                print(answer)


if __name__ == "__main__":
    main()
