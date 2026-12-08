# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local SQLite state storage. Not exposed as arbitrary-path MCP tool."""
import sqlite3,json
from contextlib import closing
from . import state

def create(path,packet,receipts=None):
    new=state.initialize(packet,receipts)
    with closing(sqlite3.connect(path)) as db,db:
        db.execute("CREATE TABLE IF NOT EXISTS research_state (id INTEGER PRIMARY KEY CHECK(id=1), snapshot TEXT NOT NULL, head TEXT NOT NULL)")
        db.execute("INSERT INTO research_state VALUES (1,?,?)",(json.dumps(new,ensure_ascii=False),new["head"]))
    return new

def read(path):
    with closing(sqlite3.connect(path)) as db:
        row=db.execute("SELECT snapshot,head FROM research_state WHERE id=1").fetchone()
        if row is None:raise ValueError("empty ledger")
        s=json.loads(row[0]);state.replay(s,row[1]);return s

def apply(path,operation,approval,expected_head):
    with closing(sqlite3.connect(path)) as db,db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT snapshot,head FROM research_state WHERE id=1").fetchone()
        if row is None:raise ValueError("empty ledger")
        if row[1]!=expected_head:raise ValueError("stale ledger head")
        s=json.loads(row[0]);state.replay(s,row[1])
        new=state.commit(s,operation,approval,expected_head)
        cur=db.execute("UPDATE research_state SET snapshot=?,head=? WHERE id=1 AND head=?",(json.dumps(new,ensure_ascii=False),new["head"],expected_head))
        if cur.rowcount!=1:raise ValueError("concurrent state change")
    return new
