import sqlite3
from pathlib import Path
from tools import TICKETS

db_path=Path(__file__).with_name("tickets.db")
conn =sqlite3.connect(db_path)

try:
    with conn:
        conn.execute("""
        CREATE TABLE tickets (
        ticked_id TEXT PRIMARY KEY,
        title TEXT not null,
        status TEXT not null,
        note TEXT not null,
        )
    """)
    for ticket_id, ticket in TICKETS.items():
        conn.execute(
            """
            INSERT INTO tickets(ticked_id, title, status, note)
            VALUES(?,?,?,?)
            ON CONFLICT (ticked_id) DO NOTHING
            """
        )
    rows=conn.execute(
            "SELECT ticket_id,status from tickets order by ticket_id"
       ).fetchall()
    for ticket_id, status in rows:
        print(ticket_id,status)
finally:
    conn.close()