# 模拟数据，用工单编号作为字典的键
TICKETS = {
    "T1001": {
        "title": "模型接口请求超时",
        "status": "处理中",
        "note": "正在检查网络连接和上游响应"
    },
    "T1002": {
        "title": "用户无法登录",
        "status": "已解决",
        "note": "已重置账号权限"
    },
    "T1003": {
        "title": "Docker 容器启动失败",
        "status": "待处理",
        "note": "等待检查启动日志"
    },
    "T1004": {
        "title": "知识库搜索不到文档",
        "status": "处理中",
        "note": "正在检查文档是否完成索引"
    },
    "T1005": {
        "title": "服务端口被占用",
        "status": "已解决",
        "note": "已更换宿主机端口"
    }
}
def get_ticket(ticket_id):
    ticket=TICKETS.get(ticket_id)
    if ticket is None:
        return {
            "ok": False,
            "ticket_id": ticket_id,
            "error": "工单不存在"
        }
    return {
            "ok": True,
            "ticket_id": ticket_id,
            "ticket": ticket
    }
if __name__ =="__main__":
    print(get_ticket("T1001"))
    print(get_ticket("T9999"))

