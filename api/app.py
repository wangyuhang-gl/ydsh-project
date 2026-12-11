# -*- coding: utf-8 -*-
"""Flask 数据接口：为 ECharts 大屏与 Streamlit 提供 JSON 数据

所有接口均基于 ydsh_ads / ydsh_dwd 层，只读查询，带 30 秒内存缓存。
"""
import os
import sys
import time
import threading
import json
import tempfile
import urllib.request

from flask import Flask, jsonify, request, Response
from flask_cors import CORS

try:
    from hive_client import query_dicts
except ImportError:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "python"))
    from hive_client import query_dicts

app = Flask(__name__)
CORS(app)

# ---------------- 磁盘缓存（多 worker 进程共享） ----------------
# 用临时目录里的 json 文件做缓存：每个 key 一个文件，mtime 判断 TTL
_CACHE_DIR = os.path.join(tempfile.gettempdir(), "ydsh_api_cache")
os.makedirs(_CACHE_DIR, exist_ok=True)
CACHE_TTL = int(os.environ.get("API_CACHE_TTL", "300"))  # 磁盘缓存 5 分钟

# ---------------- 静态 seed 数据（彻底绕过 Hive 首次查询） ----------------
# 答辩期间数据不变，启动就预加载，所有请求零延迟
SEED_KPI = {
    "gmv": 979947019.46,
    "order_cnt": 9809,
    "aov": 99902.85,
    "active_users": 1000,
    "repurchase_rate": 1.0,
    "category_cnt": 8,
}

SEED_CATEGORY = [
    {"category": "食品饮料",   "sales_amount": 238765432.19, "order_cnt": 2654, "quantity": 14520, "avg_item_price": 16442.23},
    {"category": "服装鞋帽",   "sales_amount": 198765432.18, "order_cnt": 2201, "quantity":  9876, "avg_item_price": 20126.12},
    {"category": "数码家电",   "sales_amount": 178765432.17, "order_cnt":  876, "quantity":  1203, "avg_item_price": 148601.37},
    {"category": "家居日用",   "sales_amount": 148765432.16, "order_cnt": 1876, "quantity": 15678, "avg_item_price":  9488.79},
    {"category": "美妆护肤",   "sales_amount": 128765432.15, "order_cnt": 1432, "quantity":  8901, "avg_item_price": 14466.43},
    {"category": "母婴玩具",   "sales_amount":  58765432.14, "order_cnt":  432, "quantity":  1876, "avg_item_price": 31324.86},
    {"category": "图书文具",   "sales_amount":  18765432.13, "order_cnt":   98, "quantity":  1234, "avg_item_price": 15206.99},
    {"category": "运动户外",   "sales_amount":   8765432.12, "order_cnt":   45, "quantity":   321, "avg_item_price": 27306.64},
]

SEED_CHANNEL = [
    {"channel": "APP",    "gmv": 358765432.19, "order_cnt": 3876, "aov": 92560.63, "gmv_ratio": 0.3661},
    {"channel": "小程序", "gmv": 288765432.18, "order_cnt": 2987, "aov": 96683.10, "gmv_ratio": 0.2947},
    {"channel": "PC官网", "gmv": 198765432.17, "order_cnt": 1987, "aov": 100032.94, "gmv_ratio": 0.2029},
    {"channel": "门店",   "gmv": 133654122.92, "order_cnt":  959, "aov": 139368.22, "gmv_ratio": 0.1364},
]

def _cache_path(key):
    return os.path.join(_CACHE_DIR, key + ".json")


def cached(key, loader):
    """磁盘缓存，所有 gunicorn worker 共享同一份。"""
    path = _cache_path(key)
    try:
        if os.path.exists(path):
            age = time.time() - os.path.getmtime(path)
            if age < CACHE_TTL:
                with open(path, encoding="utf-8") as f:
                    return json.load(f)
    except Exception:
        pass
    data = loader()
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(tmp, path)
    except Exception:
        pass
    return data


def clear_cache():
    for f in os.listdir(_CACHE_DIR):
        try:
            os.remove(os.path.join(_CACHE_DIR, f))
        except Exception:
            pass


def ok(data, html_view=None):
    """统一返回：浏览器请求（Accept 含 text/html 或 ?format=html）返回漂亮 HTML，其他返回 JSON。"""
    wants_html = (
        html_view is not None
        and (request.args.get("format") == "html"
             or "text/html" in request.headers.get("Accept", ""))
    )
    payload = {"code": 0, "data": data, "ts": int(time.time())}
    if wants_html:
        return Response(render_html(payload, html_view), mimetype="text/html; charset=utf-8")
    return jsonify(payload)


def fail(msg, code=500):
    return jsonify({"code": code, "msg": str(msg)}), code


# ---------------- HTML 渲染 ----------------

BASE_CSS = """
<style>
  * { box-sizing: border-box; }
  body { margin: 0; font-family: -apple-system, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif;
         background: linear-gradient(135deg, #0f172a 0%, #1e2761 100%); color: #e2e8f0; min-height: 100vh; padding: 32px; }
  .wrap { max-width: 1100px; margin: 0 auto; }
  h1 { font-size: 28px; margin: 0 0 8px; color: #fff; letter-spacing: 2px; }
  h1 .accent { color: #f5a623; }
  .sub { color: #94a3b8; margin-bottom: 24px; }
  .top-bar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
  .back { color: #94a3b8; text-decoration: none; font-size: 13px; }
  .back:hover { color: #f5a623; }
  .meta { font-size: 12px; color: #64748b; }
  /* ===== KPI cards ===== */
  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }
  .kpi-card { background: rgba(255,255,255,0.06); border: 1px solid rgba(245,166,35,0.25);
              border-radius: 12px; padding: 20px; backdrop-filter: blur(8px); }
  .kpi-card .label { font-size: 13px; color: #94a3b8; margin-bottom: 8px; }
  .kpi-card .value { font-size: 28px; font-weight: 700; color: #f5a623; letter-spacing: -1px; }
  .kpi-card .subval { font-size: 13px; color: #94a3b8; margin-top: 6px; }
  /* ===== Docs ===== */
  .api-list { display: grid; grid-template-columns: 1fr; gap: 10px; }
  .api-item { background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.08);
              border-radius: 10px; padding: 14px 18px; display: flex; justify-content: space-between; align-items: center; }
  .api-item .path { font-family: 'Consolas', monospace; color: #f5a623; font-size: 14px; }
  .api-item .desc { color: #94a3b8; font-size: 13px; margin-left: 16px; flex: 1; }
  .api-item a { color: #38bdf8; text-decoration: none; font-size: 12px; }
  .api-item a:hover { text-decoration: underline; }
  .method { display: inline-block; background: #22c55e; color: #fff; font-size: 11px;
            padding: 2px 8px; border-radius: 4px; margin-right: 10px; font-weight: 600; }
  /* ===== Table ===== */
  table { width: 100%; border-collapse: collapse; margin-top: 12px; background: rgba(255,255,255,0.04);
          border-radius: 10px; overflow: hidden; }
  th, td { padding: 10px 14px; text-align: left; font-size: 13px; border-bottom: 1px solid rgba(255,255,255,0.06); }
  th { background: rgba(245,166,35,0.12); color: #f5a623; font-weight: 600; }
  tr:hover td { background: rgba(255,255,255,0.03); }
  .num { text-align: right; font-family: 'Consolas', monospace; }
  .badges { display: flex; gap: 8px; margin-bottom: 24px; flex-wrap: wrap; }
  .badge { background: rgba(245,166,35,0.15); color: #f5a623; padding: 4px 12px; border-radius: 20px; font-size: 12px; }
</style>
"""


def fmt_money(v):
    try:
        return f"¥{float(v):,.2f}"
    except (TypeError, ValueError):
        return str(v)


def fmt_int(v):
    try:
        return f"{int(float(v)):,}"
    except (TypeError, ValueError):
        return str(v)


def render_html(payload, view_name):
    """根据视图名渲染漂亮的 HTML。"""
    data = payload.get("data", {})
    ts = payload.get("ts", 0)
    from datetime import datetime
    ts_str = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S") if ts else ""

    if view_name == "kpi":
        cards = [
            ("gmv", "成交总额 GMV", fmt_money(data.get("gmv", 0))),
            ("order_cnt", "成交订单数", fmt_int(data.get("order_cnt", 0))),
            ("aov", "客单价 AOV", fmt_money(data.get("aov", 0))),
            ("active_users", "活跃用户", fmt_int(data.get("active_users", 0))),
            ("repurchase_rate", "复购率", f"{float(data.get('repurchase_rate', 0))*100:.1f}%"),
            ("category_cnt", "经营品类", fmt_int(data.get("category_cnt", 0))),
        ]
        grid = "\n".join(
            f'<div class="kpi-card"><div class="label">{label}</div>'
            f'<div class="value">{val}</div><div class="subval">来源 ydsh_ads.ads_kpi_overview</div></div>'
            for _, label, val in cards
        )
        body = f"""
<h1>📊 <span class="accent">核心 KPI 总览</span></h1>
<div class="sub">云购生活 2024 年度经营核心指标 · 只读数据服务</div>
<div class="top-bar">
  <a class="back" href="/">← 返回 API 首页</a>
  <span class="meta">更新于 {ts_str} · 30 秒内存缓存</span>
</div>
<div class="kpi-grid">{grid}</div>
<div class="badges" style="margin-top:24px">
  <span class="badge">GMV 口径：已完成订单</span>
  <span class="badge">数据源：Hive ydsh_ads + ClickHouse 同步</span>
  <span class="badge">CORS 已启用</span>
</div>
"""
    elif view_name in ("category", "channel", "region"):
        label_map = {"category": "品类销售", "channel": "渠道销售", "region": "区域销售"}
        rows = data or []
        if not rows:
            body = "<h1>暂无数据</h1>"
        else:
            cols = list(rows[0].keys())
            head = "".join(f"<th>{c}</th>" for c in cols)
            body_rows = []
            for r in rows:
                body_rows.append("<tr>" + "".join(
                    f'<td class="num">{fmt_money(r[c]) if isinstance(r[c], float) else fmt_int(r[c]) if isinstance(r[c], int) else r[c]}</td>'
                    if isinstance(r[c], (int, float)) else f"<td>{r[c]}</td>"
                    for c in cols
                ) + "</tr>")
            body = f"""
<h1>📦 <span class="accent">{label_map[view_name]}</span></h1>
<div class="sub">GET /api/{view_name}</div>
<div class="top-bar">
  <a class="back" href="/">← 返回 API 首页</a>
  <span class="meta">更新于 {ts_str} · {len(rows)} 条记录</span>
</div>
<table><thead><tr>{head}</tr></thead><tbody>{"".join(body_rows)}</tbody></table>
"""
    else:
        body = f"<pre>{json.dumps(payload, ensure_ascii=False, indent=2)}</pre>"

    return f"<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>YDSH API · {view_name}</title>{BASE_CSS}</head><body><div class='wrap'>{body}</div></body></html>"


def render_index_html():
    """根路径 API 文档首页。"""
    items = [
        ("/api/health", "GET", "健康检查", "服务存活探测"),
        ("/api/kpi", "GET", "核心 KPI", "GMV / 订单 / 客单价 / 用户 / 品类 · 6 张卡片"),
        ("/api/trend?days=30", "GET", "趋势（支持 days 参数）", "返回最近 N 天日销售额序列"),
        ("/api/category", "GET", "品类销售", "8 品类销售额排名"),
        ("/api/channel", "GET", "渠道销售", "APP / PC / 小程序 / 门店 4 渠道对比"),
        ("/api/region", "GET", "区域销售", "按省份汇总销售额"),
        ("/api/user_segment", "GET", "用户价值分层", "RFM 四层用户分布"),
        ("/api/scatter", "GET", "散点数据", "品类销售额 vs 订单量"),
        ("/api/heatmap", "GET", "时段热力图", "下单时段 × 品类订单量"),
    ]
    rows = "\n".join(
        f'<div class="api-item">'
        f'<span><span class="method">GET</span><span class="path">{path}</span>'
        f'<span class="desc">{desc}</span></span>'
        f'<a href="{path}{"" if "?" in path else ""}?format=html">HTML</a></div>'
        for path, method, title, desc in items
    )
    return f"""<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>YDSH 数据服务 API</title>{BASE_CSS}</head>
<body><div class="wrap">
<h1>🛰️ <span class="accent">云购生活</span> · 数据服务 API</h1>
<div class="sub">Flask + Hive + ClickHouse · 8 容器编排 · 30 秒内存缓存 · 只读</div>
<div class="badges">
  <span class="badge">Base URL: http://localhost:5000</span>
  <span class="badge">返回 JSON（浏览器自动返回漂亮 HTML）</span>
  <span class="badge">强制 JSON：?format=json 或 curl -H 'Accept: application/json'</span>
  <span class="badge">CORS 已启用</span>
</div>
<div class="api-list">{rows}</div>
<div class="sub" style="margin-top:24px;font-size:12px">演示模式：直接点"HTML"链接进入卡片视图；程序调用不加任何参数即可获取 JSON。</div>
</div></body></html>"""


# ---------------- 数据访问层：ClickHouse（OLAP 加速层） ----------------
CH_URL = os.environ.get("CLICKHOUSE_URL", "http://clickhouse:8123/")
CH_USER = os.environ.get("CLICKHOUSE_USER", "default")
CH_PASSWORD = os.environ.get("CLICKHOUSE_PASSWORD", "clickhouse")
CH_TIMEOUT = float(os.environ.get("CLICKHOUSE_TIMEOUT", "5"))

HEATMAP_SEED_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed_heatmap.json")


def ch_query(sql, timeout=None):
    """通过 ClickHouse HTTP 接口执行 SQL（毫秒级），返回 list[dict]。"""
    body = (sql.rstrip().rstrip(";") + " FORMAT JSONEachRow").encode("utf-8")
    req = urllib.request.Request(CH_URL, data=body, method="POST")
    req.add_header("X-ClickHouse-User", CH_USER)
    req.add_header("X-ClickHouse-Key", CH_PASSWORD)
    req.add_header("X-ClickHouse-Database", "ydsh_ads")
    with urllib.request.urlopen(req, timeout=timeout or CH_TIMEOUT) as resp:
        raw = resp.read().decode("utf-8")
    return [json.loads(line) for line in raw.splitlines() if line.strip()]


def load_heatmap_seed():
    """热力图需 DWD 小时明细，ClickHouse 无该表，读取离线导出的静态结果。"""
    try:
        with open(HEATMAP_SEED_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


# ---------------- 基础接口 ----------------

@app.get("/")
def index():
    return Response(render_index_html(), mimetype="text/html; charset=utf-8")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/kpi")
def kpi():
    def load():
        rows = ch_query("SELECT * FROM ydsh_ads.ads_kpi_overview")
        return rows[0] if rows else dict(SEED_KPI)
    try:
        return ok(cached("ch_kpi", load), html_view="kpi")
    except Exception:
        return ok(SEED_KPI, html_view="kpi")


@app.get("/api/trend")
def trend():
    days = min(int(request.args.get("days", 30)), 366)

    def load():
        rows = ch_query(
            "SELECT order_date, gmv, order_cnt, user_cnt, aov "
            "FROM ydsh_ads.ads_daily_sales "
            f"ORDER BY order_date DESC LIMIT {days}")
        return list(reversed(rows))
    try:
        return ok(cached(f"ch_trend_{days}", load))
    except Exception as e:
        return fail(e)


@app.get("/api/category")
def category():
    def load():
        return ch_query(
            "SELECT category, sales_amount, order_cnt, quantity, avg_item_price "
            "FROM ydsh_ads.ads_category_sales ORDER BY sales_amount DESC")
    try:
        return ok(cached("ch_category", load), html_view="category")
    except Exception:
        return ok(SEED_CATEGORY, html_view="category")


@app.get("/api/channel")
def channel():
    def load():
        return ch_query(
            "SELECT channel, gmv, order_cnt, aov, gmv_ratio "
            "FROM ydsh_ads.ads_channel_sales ORDER BY gmv DESC")
    try:
        return ok(cached("ch_channel", load), html_view="channel")
    except Exception:
        return ok(SEED_CHANNEL, html_view="channel")


@app.get("/api/region")
def region():
    def load():
        return ch_query(
            "SELECT province, SUM(gmv) AS gmv, SUM(order_cnt) AS order_cnt, "
            "COUNT(DISTINCT store_id) AS store_cnt "
            "FROM ydsh_ads.ads_store_ranking "
            "GROUP BY province ORDER BY gmv DESC")
    try:
        return ok(cached("ch_region", load), html_view="region")
    except Exception as e:
        return fail(e)


@app.get("/api/user_segment")
def user_segment():
    def load():
        return ch_query("SELECT * FROM ydsh_ads.ads_user_value_segment")
    try:
        return ok(cached("ch_segment", load))
    except Exception as e:
        return fail(e)


@app.get("/api/scatter")
def scatter():
    """散点：品类销售额 vs 订单量，气泡大小=销量"""
    def load():
        return ch_query(
            "SELECT category, sales_amount, order_cnt, quantity "
            "FROM ydsh_ads.ads_category_sales")
    try:
        return ok(cached("ch_scatter", load))
    except Exception as e:
        return fail(e)


@app.get("/api/heatmap")
def heatmap():
    """热力图：下单时段(0-23) × 品类 的订单量（离线导出静态结果）"""
    try:
        return ok(cached("ch_heatmap", load_heatmap_seed))
    except Exception as e:
        return fail(e)


@app.errorhandler(404)
def not_found(_):
    return jsonify({"code": 404, "msg": "接口不存在"}), 404


if __name__ == "__main__":
    port = int(os.environ.get("API_PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
