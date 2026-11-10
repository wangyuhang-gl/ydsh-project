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
from nl2sql import load_schema, build_schema_text, build_prompt, generate_sql, validate_sql  # noqa: E402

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
    with st.spinner("正在生成 SQL 并执行…"):
        sql = None
        err = None
        try:
            schema = load_schema()
            sql = generate_sql(question, build_schema_text(schema))
        except Exception as e:
            err = f"大模型调用失败：{e}"

        # 无 Key 时回落到内置示例 SQL，保证闭环可演示
        if sql is None and not has_key:
            sql = DEMO_QA.get(question)
            if sql:
                st.info("未配置 API Key，已使用内置示例 SQL 演示完整闭环。")

        if err:
            st.error(err)
        elif not sql:
            st.warning("未能生成 SQL。请配置 DEEPSEEK_API_KEY，或在左侧选择一个示例问题。")
        else:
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
