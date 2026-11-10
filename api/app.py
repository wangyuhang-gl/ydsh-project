# -*- coding: utf-8 -*-
"""Flask 数据接口：为 ECharts 大屏与 Streamlit 提供 JSON 数据

所有接口均基于 ydsh_ads / ydsh_dwd 层，只读查询，带 30 秒内存缓存。
"""
import os
import sys
import time
import threading

from flask import Flask, jsonify, request
from flask_cors import CORS

try:
    from hive_client import query_dicts
except ImportError:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "python"))
    from hive_client import query_dicts

app = Flask(__name__)
CORS(app)

_cache = {}
_cache_lock = threading.Lock()
CACHE_TTL = int(os.environ.get("API_CACHE_TTL", "30"))


def cached(key, loader):
    now = time.time()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < CACHE_TTL:
            return hit[1]
    data = loader()
    with _cache_lock:
        _cache[key] = (now, data)
    return data


def ok(data):
    return jsonify({"code": 0, "data": data, "ts": int(time.time())})


def fail(msg, code=500):
    return jsonify({"code": code, "msg": str(msg)}), code


# ---------------- 基础接口 ----------------

@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/kpi")
def kpi():
    def load():
        rows = query_dicts("SELECT * FROM ydsh_ads.ads_kpi_overview")
        return rows[0] if rows else {}
    try:
        return ok(cached("kpi", load))
    except Exception as e:
        return fail(e)


@app.get("/api/trend")
def trend():
    days = min(int(request.args.get("days", 30)), 366)

    def load():
        sql = ("SELECT order_date, gmv, order_cnt, user_cnt, aov, weekday "
               "FROM ydsh_ads.ads_daily_sales "
               f"ORDER BY order_date DESC LIMIT {days}")
        rows = query_dicts(sql)
        return list(reversed(rows))
    try:
        return ok(cached(f"trend_{days}", load))
    except Exception as e:
        return fail(e)


@app.get("/api/category")
def category():
    def load():
        return query_dicts(
            "SELECT category, sales_amount, order_cnt, quantity, avg_item_price "
            "FROM ydsh_ads.ads_category_sales ORDER BY sales_amount DESC")
    try:
        return ok(cached("category", load))
    except Exception as e:
        return fail(e)


@app.get("/api/channel")
def channel():
    def load():
        return query_dicts(
            "SELECT channel, gmv, order_cnt, aov, gmv_ratio "
            "FROM ydsh_ads.ads_channel_sales ORDER BY gmv DESC")
    try:
        return ok(cached("channel", load))
    except Exception as e:
        return fail(e)


@app.get("/api/region")
def region():
    def load():
        return query_dicts(
            "SELECT province, SUM(gmv) AS gmv, SUM(order_cnt) AS order_cnt, "
            "COUNT(DISTINCT store_id) AS store_cnt "
            "FROM ydsh_ads.ads_store_ranking "
            "GROUP BY province ORDER BY gmv DESC")
    try:
        return ok(cached("region", load))
    except Exception as e:
        return fail(e)


@app.get("/api/user_segment")
def user_segment():
    def load():
        return query_dicts(
            "SELECT segment, user_cnt, total_amount, avg_amount, user_ratio, amount_ratio "
            "FROM ydsh_ads.ads_user_value_segment ORDER BY total_amount DESC")
    try:
        return ok(cached("segment", load))
    except Exception as e:
        return fail(e)


@app.get("/api/scatter")
def scatter():
    """散点：品类销售额 vs 订单量，气泡大小=销量"""
    def load():
        return query_dicts(
            "SELECT category, sales_amount, order_cnt, quantity "
            "FROM ydsh_ads.ads_category_sales")
    try:
        return ok(cached("scatter", load))
    except Exception as e:
        return fail(e)


@app.get("/api/heatmap")
def heatmap():
    """热力图：下单时段(0-23) × 品类 的订单量"""
    def load():
        sql = (
            "SELECT substr(o.order_timestamp, 12, 2) AS hour_slot, "
            "       p.category AS category, COUNT(*) AS cnt "
            "FROM ydsh_dwd.dwd_order_fact o "
            "JOIN ydsh_dwd.dwd_order_item_fact i ON o.order_id = i.order_id "
            "JOIN ydsh_dwd.dim_product p ON i.product_id = p.product_id "
            "WHERE o.order_status = '已完成' "
            "GROUP BY substr(o.order_timestamp, 12, 2), p.category"
        )
        return query_dicts(sql)
    try:
        return ok(cached("heatmap", load))
    except Exception as e:
        return fail(e)


@app.errorhandler(404)
def not_found(_):
    return jsonify({"code": 404, "msg": "接口不存在"}), 404


if __name__ == "__main__":
    port = int(os.environ.get("API_PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
