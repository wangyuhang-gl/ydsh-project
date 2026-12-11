# -*- coding: utf-8 -*-
"""云购生活 · 智能经营问答（Streamlit + NL2SQL + ECharts）

闭环：用户提问 → 大模型生成 SQL → 安全校验 → Hive 执行 → 表格/图表渲染
"""
import os
import sys

import pandas as pd
import streamlit as st
from streamlit_echarts import st_echarts

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from hive_client import query_dicts          # noqa: E402
from nl2sql import load_schema, build_schema_text, build_prompt, generate_sql, validate_sql, rule_based_fallback  # noqa: E402

# 预测引擎（可选导入，容器内缺 sklearn 时优雅降级）
try:
    from forecast_engine import predict_gmv, predict_orders
    _FORECAST_AVAILABLE = True
except Exception:
    _FORECAST_AVAILABLE = False

st.set_page_config(page_title="云购生活 · 智能经营问答", page_icon="📊", layout="wide")

# ---------------- 内置演示问题（无 API Key 时可用） ----------------
DEMO_QA = {
    "各品类的销售额排名如何？":
        "SELECT category, sales_amount, order_cnt, quantity, avg_item_price "
        "FROM ydsh_ads.ads_category_sales ORDER BY sales_amount DESC",
    "各渠道的 GMV 和客单价分别是多少？":
        "SELECT channel, gmv, order_cnt, aov, gmv_ratio "
        "FROM ydsh_ads.ads_channel_sales ORDER BY gmv DESC",
    "2024 年 1 月的每日销售额趋势":
        "SELECT order_date, gmv, order_cnt FROM ydsh_ads.ads_daily_sales "
        "WHERE order_date BETWEEN '2024-01-01' AND '2024-01-31' ORDER BY order_date",
    "各省份的销售额分布":
        "SELECT province, SUM(gmv) AS gmv FROM ydsh_ads.ads_store_ranking GROUP BY province ORDER BY gmv DESC",
    "整体核心指标是多少？":
        "SELECT * FROM ydsh_ads.ads_kpi_overview",
    "广东省的销售额是多少？":
        "SELECT o.order_date, ROUND(SUM(o.pay_amount),2) AS gmv, COUNT(o.order_id) AS order_cnt "
        "FROM ydsh_dwd.dwd_order_fact o JOIN ydsh_dwd.dim_store s ON o.store_id = s.store_id "
        "WHERE o.order_status='已完成' AND s.province='广东省' GROUP BY o.order_date ORDER BY o.order_date",
    "2024 年整体每日趋势":
        "SELECT order_date, gmv, order_cnt, user_cnt, aov FROM ydsh_ads.ads_daily_sales "
        "WHERE order_date >= '2024-01-01' AND order_date < '2025-01-01' ORDER BY order_date",
    "门店销售额 TOP 10":
        "SELECT store_name, province, city, gmv, order_cnt, aov "
        "FROM ydsh_ads.ads_store_ranking ORDER BY gmv DESC LIMIT 10",
    "支付方式分布":
        "SELECT pay_type, COUNT(*) AS order_cnt, ROUND(SUM(pay_amount),2) AS gmv, ROUND(AVG(pay_amount),2) AS aov "
        "FROM ydsh_dwd.dwd_order_fact WHERE order_status='已完成' GROUP BY pay_type ORDER BY gmv DESC",
    "会员等级销售额":
        "SELECT u.member_level, COUNT(DISTINCT o.user_id) AS user_cnt, ROUND(SUM(o.pay_amount),2) AS gmv "
        "FROM ydsh_dwd.dwd_order_fact o JOIN ydsh_dwd.dim_user u ON o.user_id = u.user_id "
        "WHERE o.order_status='已完成' GROUP BY u.member_level ORDER BY gmv DESC",
}


def auto_chart(df: pd.DataFrame):
    """按列类型自动选择图表：日期+数值→折线，两列(分类+数值)→柱状，占比→饼图"""
    num_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = [c for c in df.columns if c not in num_cols]
    if not num_cols:
        return None

    # 1) 日期/时间维度 → 折线图
    if cat_cols and any(k in cat_cols[0].lower() for k in ("date", "day", "month", "date_id")):
        x = df[cat_cols[0]].astype(str).tolist()
        series = [{"name": c, "type": "line", "smooth": True, "data": df[c].tolist()} for c in num_cols[:2]]
        return {
            "tooltip": {"trigger": "axis"},
            "legend": {"data": [s["name"] for s in series]},
            "xAxis": {"type": "category", "data": x},
            "yAxis": {"type": "value"},
            "series": series,
        }

    # 2) 占比列 → 饼图
    ratio_col = next((c for c in num_cols if "ratio" in c.lower()), None)
    if ratio_col and cat_cols:
        data = [{"name": str(k), "value": float(v)} for k, v in zip(df[cat_cols[0]], df[ratio_col]) if v is not None]
        return {
            "tooltip": {"trigger": "item"},
            "legend": {"type": "scroll", "orient": "vertical", "right": 10, "top": "middle"},
            "series": [{"type": "pie", "radius": ["40%", "70%"], "data": data,
                        "label": {"formatter": "{b}\n{d}%"}}],
        }

    # 3) 默认柱状图
    if cat_cols:
        x = df[cat_cols[0]].astype(str).tolist()
        return {
            "tooltip": {"trigger": "axis"},
            "legend": {"data": num_cols[:2]},
            "xAxis": {"type": "category", "data": x, "axisLabel": {"rotate": 20}},
            "yAxis": {"type": "value"},
            "series": [{"name": c, "type": "bar", "data": df[c].tolist()} for c in num_cols[:2]],
        }
    return None


# ---------------- 页面 ----------------
st.title("📊 云购生活 · 智能经营问答")
st.caption("输入自然语言问题，系统自动生成 Hive SQL、校验安全后执行，并渲染为图表")

with st.sidebar:
    st.subheader("⚙️ 运行状态")
    has_key = bool(os.environ.get("DEEPSEEK_API_KEY"))
    if has_key:
        st.success("大模型已接入")
    else:
        st.warning("未配置 API Key（演示模式）")
    st.markdown("**示例问题**（点击填入）")
    picked = st.radio("选择示例", ["（自行输入）"] + list(DEMO_QA.keys()), label_visibility="collapsed")
    st.divider()
    st.markdown("**安全策略**")
    st.markdown("- 仅允许 SELECT / WITH\n- 拦截 INSERT/UPDATE/DELETE/DROP 等写操作")
    if st.button("清空对话"):
        st.session_state.history = []
        st.rerun()

if "history" not in st.session_state:
    st.session_state.history = []

question = st.text_input("请输入你的问题", value="" if picked == "（自行输入）" else picked,
                        placeholder="例如：各渠道的 GMV 和客单价分别是多少？")

col_run, col_demo = st.columns([1, 1])
run = col_run.button("🚀 提问", type="primary", use_container_width=True)
demo_run = col_demo.button("📘 查看 Prompt（演示模式）", use_container_width=True)

if demo_run:
    schema = load_schema()
    prompt = build_prompt(question or "各品类的销售额排名如何？", build_schema_text(schema))
    st.subheader("将发送给大模型的 Prompt")
    st.code(prompt, language="text")

if run and question.strip():
    q = question.strip()

    # ===== 预测问题优先处理 =====
    forecast_keywords = ("未来", "预测", "forecast", "predict", "之后", "后几天", "后面几天", "接下来")
    is_forecast = any(k in q.lower() for k in forecast_keywords)

    if is_forecast:
        if not _FORECAST_AVAILABLE:
            st.error("❌ 预测引擎未就绪（容器内缺少 sklearn）。请联系管理员安装依赖。")
        else:
            with st.spinner("🤖 正在训练模型并预测…"):
                # 判断预测目标：GMV / 订单量
                if any(k in q for k in ("订单", "单量", "order", "销量")):
                    target_name = "订单量"
                    predict_fn = predict_orders
                else:
                    target_name = "GMV"
                    predict_fn = predict_gmv

                # 解析天数
                import re
                m = re.search(r"(\d+)\s*天", q) or re.search(r"下(\d+)", q)
                horizon = int(m.group(1)) if m else 7
                horizon = max(1, min(horizon, 30))  # 限制 1~30 天

                try:
                    forecast, metrics = predict_fn(horizon=horizon)
                except Exception as e:
                    st.error(f"预测失败：{e}")
                    forecast = None

            if forecast:
                st.success(f"✅ **{target_name} 未来 {horizon} 天预测** · 模型：{metrics.get('method', '—')}")
                st.caption(f"训练集 {metrics.get('train_days', '—')} 天 · 测试集鲁棒 MAPE {metrics.get('mape_robust', '—')}% · "
                           f"数据范围 {metrics.get('data_range', '—')}")
                df_f = pd.DataFrame(forecast)
                val_col = [c for c in df_f.columns if c.startswith("predicted_")][0]
                # 表格
                st.dataframe(df_f, use_container_width=True, height=min(260, 40 + horizon * 35))
                # 折线图
                chart = {
                    "tooltip": {"trigger": "axis"},
                    "xAxis": {"type": "category", "data": df_f["date"].tolist()},
                    "yAxis": {"type": "value"},
                    "series": [{"name": f"预测 {target_name}", "type": "line", "smooth": True,
                                "data": df_f[val_col].tolist(), "markPoint": {
                                    "data": [{"type": "max", "name": "峰值"}, {"type": "min", "name": "谷值"}]}}],
                }
                st.subheader("③ 预测曲线")
                st_echarts(chart, height="360px")
                # 汇总
                total = df_f[val_col].sum()
                st.metric(f"未来 {horizon} 天 {target_name} 合计",
                          f"¥{total:,.2f}" if "GMV" in target_name else f"{int(total):,}")
                st.session_state.history.append(
                    {"q": q, "sql": f"[预测引擎] {target_name} × {horizon}天", "rows": horizon})
        st.stop()  # 预测流程结束，不走下面的 SQL 链路

    # ===== 原 NL2SQL 链路 =====
    with st.spinner("正在生成 SQL 并执行…"):
        sql = None
        err = None
        source = "unknown"
        try:
            schema = load_schema()
            sql = generate_sql(question, build_schema_text(schema))
            if sql:
                source = "llm"
        except Exception as e:
            err = f"大模型调用失败：{e}"

        # 兜底 1：内置示例精确匹配
        if not sql and not err:
            sql = DEMO_QA.get(question)
            if sql:
                source = "demo"

        # 兜底 2：规则引擎关键词匹配
        if not sql and not err:
            sql = rule_based_fallback(question)
            if sql:
                source = "rule"

        if err:
            st.error(err)
        elif not sql:
            st.warning("未能生成 SQL。请配置 DEEPSEEK_API_KEY，或在左侧选择一个示例问题。")
        else:
            hint = {"llm": "大模型生成", "demo": "内置演示 SQL", "rule": "规则引擎匹配"}.get(source, source)
            st.info(f"来源：**{hint}**（演示模式已开启，不依赖外部 API）")
            valid, msg = validate_sql(sql)
            st.subheader("① 生成的 SQL")
            st.code(sql, language="sql")

            if not valid:
                st.error(f"⛔ 安全校验未通过：{msg}")
            else:
                st.success(f"✅ 安全校验通过：{msg}")
                st.subheader("② 执行结果")
                try:
                    rows = query_dicts(sql)
                    df = pd.DataFrame(rows)
                    if df.empty:
                        st.warning("查询无数据")
                    else:
                        st.dataframe(df, use_container_width=True, height=260)
                        chart = auto_chart(df)
                        if chart:
                            st.subheader("③ 图表渲染")
                            st_echarts(chart, height="380px")
                        st.session_state.history.append({"q": question, "sql": sql, "rows": len(df)})
                except Exception as e:
                    st.error(f"执行失败：{e}")

if st.session_state.history:
    st.divider()
    st.subheader("📝 历史对话")
    for i, h in enumerate(reversed(st.session_state.history[-10:]), 1):
        st.markdown(f"**{i}. {h['q']}** — 返回 {h['rows']} 行")
        with st.expander("查看 SQL"):
            st.code(h["sql"], language="sql")
