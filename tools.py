from pathlib import Path
import sqlite3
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
    db_path=Path(__file__).with_name("tickets.db")
    conn=sqlite3.connect(db_path)
    try:
        cursor=conn.execute(
            """
            SELECT title,status,note
            from tickets
            where ticket_id=?
            
            """,
            (ticket_id,)
        )
        row=cursor.fetchone()
    finally:
        conn.close()

    if row is None:
        return{
            "ok": False,
            "ticket_id": ticket_id,
            "error": "工单不存在"
        }

    return{
        "ok": True,
        "ticket_id": ticket_id,
        "ticket": {
            "title": row[0],
            "status": row[1],
            "note": row[2]
        }
    }


def search_doc(query):
    query=query.strip().lower()
    if not query:
        return []
    docs_dir=Path(__file__).parent / "docs"
    results=[]
    for path in sorted(docs_dir.glob("*.md")):
        content=path.read_text(encoding="utf-8")
        keywords=[]
        for line in content.splitlines():
            line=line.strip()
            if line.startswith("关键词"):
                words=line.removeprefix("关键词：").split("、")
                for word in words:
                    word=word.strip().lower()
                    if word:
                        keywords.append(word)
                break
        matched=[]
        for keyword in keywords:
            if keyword in query:
                matched.append(keyword)

        if matched:
            results.append(
                {
                    "doc_id":path.stem,
                    "content":content,
                    "matched_keywords":matched
                }
            )
    return results
if __name__=="__main__":
    print(get_ticket("T1001"))
    print(get_ticket("T9999"))


