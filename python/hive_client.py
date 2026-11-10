# -*- coding: utf-8 -*-
"""统一 Hive 查询客户端

两种运行模式：
  1. 容器模式：设置环境变量 HIVE_HOST=hive-server，用 pyhive 直连 10000 端口
  2. 本地模式：未设置 HIVE_HOST，通过 docker exec + beeline 查询

对外统一返回 (columns, rows) 或 list[dict]。
"""
import os
import subprocess
import csv
import io

HIVE_HOST = os.environ.get("HIVE_HOST", "").strip()
HIVE_PORT = int(os.environ.get("HIVE_PORT", "10000"))
HIVE_USER = os.environ.get("HIVE_USER", "hive")
HIVE_AUTH = os.environ.get("HIVE_AUTH", "NONE")
DEFAULT_DB = os.environ.get("HIVE_DB", "ydsh_ads")
HIVE_CONTAINER = os.environ.get("HIVE_CONTAINER", "ydsh-hive-server")


def _query_pyhive(sql, db):
    from pyhive import hive
    conn = hive.Connection(
        host=HIVE_HOST, port=HIVE_PORT, username=HIVE_USER,
        database=db or DEFAULT_DB, auth=HIVE_AUTH,
    )
    try:
        cur = conn.cursor()
        cur.execute(sql)
        columns = [d[0].split(".")[-1] for d in cur.description] if cur.description else []
        rows = cur.fetchall()
        return columns, rows
    finally:
        conn.close()


def _query_beeline(sql, db):
    target = f"jdbc:hive2://localhost:10000/{db or DEFAULT_DB}"
    cmd = [
        "docker", "exec", HIVE_CONTAINER, "beeline", "-u", target,
        "--silent=true", "--outputformat=csv2", "-e", sql,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"beeline 执行失败: {proc.stderr[-800:]}")
    lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
    if not lines:
        return [], []
    reader = list(csv.reader(io.StringIO("\n".join(lines))))
    columns, rows = reader[0], reader[1:]
    return columns, rows


def query(sql, db=None):
    """执行 SQL，返回 (columns, rows)"""
    if HIVE_HOST:
        return _query_pyhive(sql, db)
    return _query_beeline(sql, db)


def query_dicts(sql, db=None):
    """执行 SQL，返回 list[dict]，自动把数值字符串转成数值"""
    columns, rows = query(sql, db)
    out = []
    for row in rows:
        item = {}
        for col, val in zip(columns, row):
            item[col] = _coerce(val)
        out.append(item)
    return out


def _coerce(val):
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return val
    s = str(val).strip()
    if s in ("", "NULL", "\\N", "None"):
        return None
    try:
        if "." in s or "e" in s.lower():
            return float(s)
        return int(s)
    except ValueError:
        return s
