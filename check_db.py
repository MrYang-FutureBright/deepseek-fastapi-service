import sqlite3
from pathlib import Path
from langchain_agent_demo import get_history, generate_title

def get_or_create_title(
        conn: sqlite3.Connection,
        session_id: str
)->str:
    row=conn.execute(
        """
        SELECT title
        FROM session_titles
        WHERE session_id = ?
        """,
        (session_id,)
    ).fetchone()
    if row is not None:
        print("从数据库中读取标题:")
        return row[0]
    history=get_history(session_id)
    if not history:
        return "未命名会话"
    print("正在调用大模型生成标题")
    title=generate_title(history)

    with conn:
        conn.execute(
            """
            insert into session_titles(
            session_id,
            title
            )
            values(?,?)
            ON CONFLICT(session_id) DO NOTHING
            """,
            (session_id,title)
        )
    return title

db_path=Path(__file__).resolve().parent / "chat_history"
if not db_path.exists():
    raise FileNotFoundError("聊天记录数据库不存在")

conn=sqlite3.connect(db_path)
try:
    with conn:
        conn.execute(
            """
            create table if not exists session_titles(
                session_id TEXT PRIMARY KEY NOT NULL,
                title TEXT NOT NULL            
            )
            
            """
        )
        rows=conn.execute(

            """
            SELECT DISTINCT thread_id
            FROM checkpoints
            """
        ).fetchall()

    sessions=[]

    for row in rows:
        sessions.append(row[0])

    print("会话数量",len(sessions))
    for session_id in sessions:
        print(session_id)
    for session_id in sessions:
        title=get_or_create_title(conn, session_id)
        print("会话编号",session_id)
        print("会话标题",title)
        print("-" * 40)

    rows = conn.execute(
        """
        SELECT DISTINCT
            c.thread_id,
            t.title
        FROM checkpoints AS c
        LEFT JOIN session_titles AS t
        ON c.thread_id = t.session_id
        """
    ).fetchall()

    for row in rows:
        print(row)

    rows = conn.execute(
        """
        SELECT *
        FROM session_titles
        """
    ).fetchall()

    print("标题表中的数据：", rows)
finally:
    conn.close()

