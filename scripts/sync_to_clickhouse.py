# -*- coding: utf-8 -*-
"""将 Hive ADS 层结果同步到 ClickHouse，供 Superset 高速查询

用法：
    python scripts/sync_to_clickhouse.py
环境变量：
    CLICKHOUSE_HOST（默认 localhost）
    CLICKHOUSE_PORT（默认 8123，HTTP 接口）
    CLICKHOUSE_USER / CLICKHOUSE_PASSWORD
"""
import os
import sys

import requests

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "python"))
from hive_client import query_dicts  # noqa: E402

CK_HOST = os.environ.get("CLICKHOUSE_HOST", "localhost")
CK_PORT = os.environ.get("CLICKHOUSE_PORT", "8123")
CK_USER = os.environ.get("CLICKHOUSE_USER", "default")
CK_PASSWORD = os.environ.get("CLICKHOUSE_PASSWORD", "clickhouse")
CK_DB = "ydsh_ads"
CK_URL = f"http://{CK_HOST}:{CK_PORT}/"

# Hive 表 -> ClickHouse 建表语句（Nullable 以兼容空值）
TABLES = {
    "ads_kpi_overview": """
        CREATE TABLE IF NOT EXISTS ydsh_ads.ads_kpi_overview (
            gmv Nullable(Float64), order_cnt Nullable(Int64), aov Nullable(Float64),
            active_users Nullable(Int64), repurchase_rate Nullable(Float64), category_cnt Nullable(Int64)
        ) ENGINE = MergeTree ORDER BY tuple()
    """,
    "ads_category_sales": """
        CREATE TABLE IF NOT EXISTS ydsh_ads.ads_category_sales (
            category Nullable(String), sales_amount Nullable(Float64), order_cnt Nullable(Int64),
            quantity Nullable(Int64), avg_item_price Nullable(Float64)
        ) ENGINE = MergeTree ORDER BY tuple()
    """,
    "ads_channel_sales": """
        CREATE TABLE IF NOT EXISTS ydsh_ads.ads_channel_sales (
            channel Nullable(String), gmv Nullable(Float64), order_cnt Nullable(Int64),
            aov Nullable(Float64), gmv_ratio Nullable(Float64)
        ) ENGINE = MergeTree ORDER BY tuple()
    """,
    "ads_daily_sales": """
        CREATE TABLE IF NOT EXISTS ydsh_ads.ads_daily_sales (
            order_date Nullable(String), gmv Nullable(Float64), order_cnt Nullable(Int64),
            user_cnt Nullable(Int64), aov Nullable(Float64), weekday Nullable(String)
        ) ENGINE = MergeTree ORDER BY tuple()
    """,
    "ads_store_ranking": """
        CREATE TABLE IF NOT EXISTS ydsh_ads.ads_store_ranking (
            store_id Nullable(String), province Nullable(String), city Nullable(String),
            gmv Nullable(Float64), order_cnt Nullable(Int64)
        ) ENGINE = MergeTree ORDER BY tuple()
    """,
    "ads_user_value_segment": """
        CREATE TABLE IF NOT EXISTS ydsh_ads.ads_user_value_segment (
            segment Nullable(String), user_cnt Nullable(Int64), total_amount Nullable(Float64),
            avg_amount Nullable(Float64), user_ratio Nullable(Float64), amount_ratio Nullable(Float64)
        ) ENGINE = MergeTree ORDER BY tuple()
    """,
}


def ck(sql, data=None):
    params = {"user": CK_USER, "password": CK_PASSWORD}
    if data is not None:
        params["query"] = sql
        body = "\n".join(data).encode("utf-8")
        resp = requests.post(CK_URL, params=params, data=body, timeout=120)
    else:
        resp = requests.post(CK_URL, params={**params, "query": sql}, timeout=120)
    if resp.status_code != 200:
        raise RuntimeError(resp.text[:500])
    return resp


def esc(v):
    if v is None:
        return "\\N"
    if isinstance(v, (int, float)):
        return str(v)
    return str(v).replace("\\", "\\\\").replace("\t", " ").replace("\n", " ")


def main():
    print(f"ClickHouse: {CK_URL}  数据库: {CK_DB}")
    ck(f"CREATE DATABASE IF NOT EXISTS {CK_DB}")

    for table, ddl in TABLES.items():
        print(f"\n[{table}] 建表…")
        ck(ddl)
        ck(f"TRUNCATE TABLE {CK_DB}.{table}")

        rows = query_dicts(f"SELECT * FROM ydsh_ads.{table}")
        if not rows:
            print("  无数据，跳过")
            continue

        cols = list(rows[0].keys())
        lines = ["\t".join(esc(r.get(c)) for c in cols) for r in rows]
        ck(f"INSERT INTO {CK_DB}.{table} ({', '.join(cols)}) FORMAT TabSeparated", data=lines)
        print(f"  同步 {len(rows)} 行")

    print("\n全部完成。可在 Superset 中配置 ClickHouse 数据源验证。")


if __name__ == "__main__":
    main()
