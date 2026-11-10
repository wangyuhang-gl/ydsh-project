# -*- coding: utf-8 -*-
"""Superset 初始化脚本（可重复执行）

作用：
  1. 注册两个数据源：ClickHouse（ADS 汇总，查询快）、Hive（明细兜底）
  2. 在 ClickHouse 数据源上创建 6 张 ADS 数据集
  3. 生成 5 张图表 + 1 个「经营分析仪表板」

用法（宿主机执行）：
    docker cp superset/bootstrap.py ydsh-superset:/tmp/bootstrap.py
    docker exec ydsh-superset python /tmp/bootstrap.py
"""
import json

from superset.app import create_app

app = create_app()

CK_URI = "clickhousedb+connect://default:clickhouse@clickhouse:8123/ydsh_ads"
HIVE_URI = "hive://hive@hive-server:10000/ydsh_ads"
TABLES = [
    "ads_kpi_overview",
    "ads_daily_sales",
    "ads_category_sales",
    "ads_channel_sales",
    "ads_store_ranking",
    "ads_user_value_segment",
]


def adhoc(col, agg, label, type_="FLOAT"):
    return {
        "expressionType": "SIMPLE",
        "column": {"column_name": col, "type": type_},
        "aggregate": agg,
        "label": label,
    }


def get_or_create_database(Database, name, uri):
    db_obj = db_session.query(Database).filter_by(database_name=name).first()
    if db_obj:
        db_obj.sqlalchemy_uri = uri
    else:
        db_obj = Database(database_name=name, sqlalchemy_uri=uri, expose_in_sqllab=True)
        db_session.add(db_obj)
    db_session.commit()
    return db_obj


with app.app_context():
    from superset import db as app_db
    db_session = app_db.session
    from superset.connectors.sqla.models import SqlaTable
    from superset.models.core import Database
    from superset.models.dashboard import Dashboard
    from superset.models.slice import Slice
    from flask_appbuilder.security.sqla.models import User

    # ---------- 1. 数据源 ----------
    ck = get_or_create_database(Database, "ClickHouse ADS", CK_URI)
    get_or_create_database(Database, "Hive 数仓", HIVE_URI)
    print(f"[1/3] 数据源就绪：ClickHouse(id={ck.id}) / Hive")

    # ---------- 2. 数据集 ----------
    datasets = {}
    for name in TABLES:
        tbl = db_session.query(SqlaTable).filter_by(table_name=name, schema="ydsh_ads").first()
        if not tbl:
            tbl = SqlaTable(table_name=name, schema="ydsh_ads", database_id=ck.id)
            db_session.add(tbl)
            db_session.commit()
        else:
            tbl.database_id = ck.id
            db_session.commit()
        tbl.fetch_metadata(commit=True)
        datasets[name] = tbl
        print(f"      数据集 {name}: {len(tbl.columns)} 列")
    print("[2/3] 数据集同步完成")

    # ---------- 3. 图表 ----------
    def ds(name):
        return f"{datasets[name].id}__table"

    charts = [
        dict(
            name="GMV 销售趋势",
            table="ads_daily_sales",
            viz_type="echarts_timeseries_line",
            params={
                "viz_type": "echarts_timeseries_line",
                "x_axis": "order_date",
                "time_range": "No filter",
                "metrics": [adhoc("gmv", "SUM", "GMV")],
                "groupby": [],
                "adhoc_filters": [],
                "row_limit": 10000,
                "seriesType": "line",
                "show_legend": True,
                "rich_tooltip": True,
                "x_axis_sort_asc": True,
            },
        ),
        dict(
            name="渠道销售占比",
            table="ads_channel_sales",
            viz_type="pie",
            params={
                "viz_type": "pie",
                "groupby": ["channel"],
                "metric": adhoc("gmv", "SUM", "GMV"),
                "time_range": "No filter",
                "adhoc_filters": [],
                "row_limit": 50,
                "sort_by_metric": True,
                "sort_ascending": False,
                "show_legend": True,
                "show_labels": True,
                "label_type": "key_percent",
                "number_format": "SMART_NUMBER",
            },
        ),
        dict(
            name="品类销售额",
            table="ads_category_sales",
            viz_type="echarts_timeseries_bar",
            params={
                "viz_type": "echarts_timeseries_bar",
                "x_axis": "category",
                "time_range": "No filter",
                "metrics": [adhoc("sales_amount", "SUM", "销售额")],
                "groupby": [],
                "adhoc_filters": [],
                "row_limit": 10000,
                "show_legend": True,
                "rich_tooltip": True,
            },
        ),
        dict(
            name="省份销售额 TOP",
            table="ads_store_ranking",
            viz_type="echarts_timeseries_bar",
            params={
                "viz_type": "echarts_timeseries_bar",
                "x_axis": "province",
                "time_range": "No filter",
                "metrics": [adhoc("gmv", "SUM", "销售额")],
                "groupby": [],
                "adhoc_filters": [],
                "row_limit": 10000,
                "show_legend": True,
                "rich_tooltip": True,
            },
        ),
        dict(
            name="用户价值分层",
            table="ads_user_value_segment",
            viz_type="pie",
            params={
                "viz_type": "pie",
                "groupby": ["segment"],
                "metric": adhoc("user_cnt", "SUM", "用户数", "BIGINT"),
                "time_range": "No filter",
                "adhoc_filters": [],
                "row_limit": 50,
                "sort_by_metric": True,
                "sort_ascending": False,
                "show_legend": True,
                "show_labels": True,
                "label_type": "key_value",
                "number_format": "SMART_NUMBER",
            },
        ),
    ]

    slices = []
    for c in charts:
        params = {"datasource": ds(c["table"]), **c["params"]}
        sl = db_session.query(Slice).filter_by(slice_name=c["name"]).first()
        if not sl:
            sl = Slice(
                slice_name=c["name"],
                datasource_type="table",
                datasource_id=datasets[c["table"]].id,
                viz_type=c["viz_type"],
            )
            db_session.add(sl)
        sl.datasource_type = "table"
        sl.datasource_id = datasets[c["table"]].id
        sl.viz_type = c["viz_type"]
        sl.params = json.dumps(params, ensure_ascii=False)
        db_session.commit()
        slices.append(sl)
        print(f"      图表 {c['name']} (id={sl.id})")
    print("[3/3] 图表创建完成")

    # ---------- 4. 仪表板 ----------
    layout_ids = []
    for idx in range(3):  # 3 行：2 + 2 + 1
        layout_ids.append(f"ROW-{idx}")

    position = {
        "DASHBOARD_VERSION_KEY": "v2",
        "ROOT_ID": {"id": "ROOT_ID", "type": "ROOT", "children": ["GRID_ID"]},
        "HEADER_ID": {"id": "HEADER_ID", "type": "HEADER", "meta": {"text": "云购生活·经营分析仪表板"}},
        "GRID_ID": {"id": "GRID_ID", "type": "GRID", "children": layout_ids, "parents": ["ROOT_ID"]},
    }
    groups = [slices[0:2], slices[2:4], slices[4:5]]
    for r_idx, group in enumerate(groups):
        row_id = f"ROW-{r_idx}"
        col_ids = []
        width = 12 // len(group) if len(group) > 1 else 12
        for c_idx, sl in enumerate(group):
            col_id = f"COLUMN-{r_idx}-{c_idx}"
            chart_id = f"CHART-{sl.id}"
            position[col_id] = {
                "id": col_id,
                "type": "COLUMN",
                "children": [chart_id],
                "parents": ["ROOT_ID", "GRID_ID", row_id],
                "meta": {"background": "BACKGROUND_TRANSPARENT", "width": width},
            }
            position[chart_id] = {
                "id": chart_id,
                "type": "CHART",
                "children": [],
                "parents": ["ROOT_ID", "GRID_ID", row_id, col_id],
                "meta": {
                    "chartId": sl.id,
                    "height": 50,
                    "width": width,
                    "sliceName": sl.slice_name,
                },
            }
            col_ids.append(col_id)
        position[row_id] = {
            "id": row_id,
            "type": "ROW",
            "children": col_ids,
            "parents": ["ROOT_ID", "GRID_ID"],
            "meta": {"background": "BACKGROUND_TRANSPARENT"},
        }

    admin = db_session.query(User).filter_by(username="admin").first()
    dash = db_session.query(Dashboard).filter_by(slug="ydsh-overview").first()
    if not dash:
        dash = Dashboard(dashboard_title="云购生活·经营分析仪表板", slug="ydsh-overview")
        db_session.add(dash)
    dash.position_json = json.dumps(position, ensure_ascii=False)
    dash.json_metadata = json.dumps(
        {
            "color_scheme": "supersetColors",
            "refresh_frequency": 0,
            "global_chart_configuration": {"scope": {"rootPath": ["ROOT_ID"], "excluded": []}},
        },
        ensure_ascii=False,
    )
    dash.slices = slices
    if admin:
        dash.owners = [admin]
    db_session.commit()
    print(f"[完成] 仪表板 id={dash.id} slug={dash.slug}")
