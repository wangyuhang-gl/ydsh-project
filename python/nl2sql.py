# -*- coding: utf-8 -*-
"""
第3周 子任务3+4：NL2SQL 系统
功能：
  - 从 Hive 抽取表 Schema（表名、字段名、字段注释）
  - 基于 LangChain 构建"自然语言 → SQL → 执行 → 结果"链路
  - Prompt 设计：系统角色 + Schema 上下文 + few-shot 示例 + 约束（仅 SELECT）
  - 支持 DeepSeek / OpenAI 兼容 API
使用：
  1. 复制 .env.example 为 .env，填入 DEEPSEEK_API_KEY
  2. 运行：python nl2sql.py
"""
import os
import re
import json
import subprocess
from dotenv import load_dotenv

load_dotenv()

BASE = r'C:\Users\86157\PyCharmMiscProject\python'
SCHEMA_FILE = os.path.join(BASE, 'hive_schema.json')

# ============================================================
# 1. Schema 抽取（从 Hive 元数据生成供大模型理解的数据库元信息）
# ============================================================
# 预定义 Schema（基于实际表结构，避免每次都连接 Hive）
PREDEFINED_SCHEMA = {
    "ydsh_dwd.dwd_order_fact": {
        "comment": "订单事实表（按 order_date 分区，一订单一行）",
        "columns": {
            "order_id": "string, 订单编号（业务主键）",
            "user_id": "string, 用户ID，关联 dim_user.user_id",
            "store_id": "string, 门店ID，关联 dim_store.store_id",
            "order_timestamp": "string, 下单时间戳 yyyy-MM-dd HH:mm:ss",
            "pay_amount": "double, 实付金额（可加度量）",
            "discount_amount": "double, 优惠金额",
            "pay_type": "string, 支付方式：微信支付/支付宝/货到付款/银行卡",
            "order_status": "string, 订单状态：已完成/待支付/已取消/退款中",
            "channel": "string, 下单渠道：APP/PC官网/小程序/门店",
            "order_date": "string, 订单日期 yyyy-MM-dd（分区字段）",
        }
    },
    "ydsh_dwd.dwd_order_item_fact": {
        "comment": "订单明细事实表（按 product_id 分 8 桶，一订单×一商品一行）",
        "columns": {
            "order_id": "string, 订单ID，关联 dwd_order_fact.order_id",
            "product_id": "string, 商品ID，关联 dim_product.product_id",
            "quantity": "int, 购买数量",
            "unit_price": "double, 商品单价",
            "discount": "double, 折扣率",
            "item_amount": "double, 明细金额 = 单价×数量×折扣",
        }
    },
    "ydsh_dwd.dim_user": {
        "comment": "用户维度表",
        "columns": {
            "user_id": "string, 用户ID（主键）",
            "user_name": "string, 用户名",
            "gender": "string, 性别：男/女/未知",
            "age": "int, 年龄",
            "city": "string, 城市",
            "province": "string, 省份",
            "region": "string, 区域 = 省份-城市",
            "member_level": "string, 会员等级：普通会员/银卡会员/金卡会员/钻石会员",
            "register_date": "string, 注册日期",
        }
    },
    "ydsh_dwd.dim_product": {
        "comment": "商品维度表",
        "columns": {
            "product_id": "string, 商品ID（主键）",
            "product_name": "string, 商品名称",
            "category": "string, 品类",
            "sub_category": "string, 子品类",
            "brand": "string, 品牌",
            "price": "double, 价格",
            "cost": "double, 成本",
        }
    },
    "ydsh_dwd.dim_store": {
        "comment": "门店维度表",
        "columns": {
            "store_id": "string, 门店ID（主键）",
            "store_name": "string, 门店名称",
            "province": "string, 省份",
            "city": "string, 城市",
            "district": "string, 区/县",
            "area": "int, 门店面积",
            "manager": "string, 店长",
        }
    },
    "ydsh_dws.dws_sales_day": {
        "comment": "按天汇总销售表（时间序列分析用）",
        "columns": {
            "order_date": "string, 订单日期",
            "gmv": "double, 成交总额",
            "order_cnt": "bigint, 订单量",
            "user_cnt": "bigint, 下单用户数",
            "aov": "double, 客单价",
        }
    },
    "ydsh_dws.dws_sales_store_day": {
        "comment": "按天×门店汇总销售表",
        "columns": {
            "order_date": "string, 订单日期",
            "store_id": "string, 门店ID",
            "province": "string, 省份",
            "city": "string, 城市",
            "gmv": "double, 成交总额",
            "order_cnt": "bigint, 订单量",
            "user_cnt": "bigint, 下单用户数",
        }
    },
    "ydsh_dws.dws_sales_category_day": {
        "comment": "按天×品类汇总销售表",
        "columns": {
            "order_date": "string, 订单日期",
            "category": "string, 品类",
            "sales_amount": "double, 品类销售额",
            "order_cnt": "bigint, 订单量",
            "quantity": "bigint, 销售数量",
        }
    },
    "ydsh_ads.ads_kpi_overview": {
        "comment": "核心KPI总览表（单行）",
        "columns": {
            "gmv": "double, 成交总额",
            "order_cnt": "bigint, 订单量",
            "aov": "double, 客单价",
            "active_users": "bigint, 活跃用户数",
            "repurchase_rate": "double, 复购率",
            "category_cnt": "bigint, 品类数",
        }
    },
}


def extract_schema_from_hive():
    """从 Hive 实际抽取 Schema（调用 beeline DESC 表）。返回 dict。"""
    schema = {}
    tables = [
        ('ydsh_dwd', 'dwd_order_fact'),
        ('ydsh_dwd', 'dwd_order_item_fact'),
        ('ydsh_dwd', 'dim_user'),
        ('ydsh_dwd', 'dim_product'),
        ('ydsh_dwd', 'dim_store'),
        ('ydsh_dws', 'dws_sales_day'),
        ('ydsh_dws', 'dws_sales_store_day'),
        ('ydsh_dws', 'dws_sales_category_day'),
        ('ydsh_ads', 'ads_kpi_overview'),
    ]
    for db, tbl in tables:
        try:
            cmd = f'docker exec ydsh-hive-server beeline -u "jdbc:hive2://localhost:10000" --silent=true --outputformat=csv2 -e "DESC {db}.{tbl};"'
            out = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30).stdout
            cols = {}
            for line in out.strip().split('\n'):
                parts = [p.strip() for p in line.split(',')]
                if len(parts) >= 2 and parts[0] and parts[0] not in ('col_name', '# col_name') and not parts[0].startswith('#'):
                    cols[parts[0]] = parts[1]
            if cols:
                schema[f'{db}.{tbl}'] = {'comment': '', 'columns': cols}
        except Exception as e:
            print(f"抽取 {db}.{tbl} 失败: {e}")
    return schema


def load_schema():
    """优先从 JSON 文件加载，否则用预定义 Schema。"""
    if os.path.exists(SCHEMA_FILE):
        with open(SCHEMA_FILE, encoding='utf-8') as f:
            return json.load(f)
    return PREDEFINED_SCHEMA


def build_schema_text(schema):
    """把 Schema dict 转成大模型可读的文本。"""
    lines = ["可用数据表与字段如下（库名.表名）：\n"]
    for tbl, info in schema.items():
        lines.append(f"表 {tbl}：{info.get('comment', '')}")
        for col, desc in info.get('columns', {}).items():
            lines.append(f"  - {col}: {desc}")
        lines.append("")
    return "\n".join(lines)


# ============================================================
# 2. Prompt 设计（系统提示词 + few-shot 示例）
# ============================================================
def build_prompt(question, schema_text):
    system_prompt = f"""你是 Hive SQL 专家，负责将用户的自然语言问题转换为可执行的 Hive SQL。

【数据库 Schema】
{schema_text}

【规则】
1. 只生成 SELECT 查询语句，禁止生成 INSERT/UPDATE/DELETE/DROP 等写操作。
2. 必须使用上面列出的表名和字段名，不要臆造不存在的表或字段。
3. 关联维度表时使用正确的外键：dwd_order_fact.user_id → dim_user.user_id，dwd_order_fact.store_id → dim_store.store_id，dwd_order_item_fact.product_id → dim_product.product_id，dwd_order_item_fact.order_id → dwd_order_fact.order_id。
4. 统计 GMV 时只计算 order_status = '已完成' 的订单。
5. 日期字段格式为 yyyy-MM-dd，用字符串比较。
6. 品类分析必须走 dwd_order_item_fact JOIN dim_product（dwd_order_fact 无 product_id）。
7. 输出只包含 SQL 语句本身，不要包含解释、markdown 代码块标记或其他文字。

【示例】
问：2024年6月的总销售额是多少？
答：SELECT ROUND(SUM(pay_amount), 2) AS gmv FROM ydsh_dwd.dwd_order_fact WHERE order_status = '已完成' AND order_date >= '2024-06-01' AND order_date < '2024-07-01';

问：销量最高的前5个品类是什么？
答：SELECT p.category, SUM(i.quantity) AS total_qty, ROUND(SUM(i.item_amount), 2) AS sales FROM ydsh_dwd.dwd_order_item_fact i JOIN ydsh_dwd.dwd_order_fact o ON i.order_id = o.order_id JOIN ydsh_dwd.dim_product p ON i.product_id = p.product_id WHERE o.order_status = '已完成' GROUP BY p.category ORDER BY total_qty DESC LIMIT 5;

问：广东省的销售额是多少？
答：SELECT ROUND(SUM(o.pay_amount), 2) AS gmv FROM ydsh_dwd.dwd_order_fact o JOIN ydsh_dwd.dim_store s ON o.store_id = s.store_id WHERE o.order_status = '已完成' AND s.province = '广东省';
"""
    return system_prompt


# ============================================================
# 3. NL2SQL 主链路：自然语言 → SQL → 执行 → 结果
# ============================================================
def generate_sql(question, schema_text):
    """调用大模型生成 SQL。"""
    api_key = os.environ.get('DEEPSEEK_API_KEY') or os.environ.get('OPENAI_API_KEY')
    base_url = os.environ.get('DEEPSEEK_BASE_URL', 'https://api.deepseek.com')

    if not api_key:
        # 无 Key 时返回演示模式（构造 Prompt 但不调用 API）
        prompt = build_prompt(question, schema_text)
        print("\n[演示模式] 未检测到 API Key，以下是将发送给大模型的 Prompt：")
        print("=" * 70)
        print(prompt)
        print("=" * 70)
        print(f"\n[演示模式] 用户问题: {question}")
        print("请配置 .env 中的 DEEPSEEK_API_KEY 后重新运行以获取真实 SQL。")
        return None

    from openai import OpenAI
    client = OpenAI(api_key=api_key, base_url=base_url)
    system_prompt = build_prompt(question, schema_text)

    resp = client.chat.completions.create(
        model=os.environ.get('LLM_MODEL', 'deepseek-chat'),
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question},
        ],
        temperature=0.1,
        max_tokens=1024,
    )
    sql = resp.choices[0].message.content.strip()
    # 去除可能的 markdown 代码块标记
    sql = re.sub(r'^```sql\s*', '', sql, flags=re.IGNORECASE)
    sql = re.sub(r'^```\s*', '', sql)
    sql = re.sub(r'\s*```$', '', sql)
    return sql.strip()


def validate_sql(sql):
    """校验生成的 SQL：必须是 SELECT，禁止危险操作。"""
    if not sql:
        return False, "SQL 为空"
    sql_upper = sql.strip().upper()
    if not sql_upper.startswith('SELECT') and not sql_upper.startswith('WITH'):
        return False, f"SQL 必须以 SELECT 或 WITH 开头，实际: {sql[:50]}"
    dangerous = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'CREATE', 'TRUNCATE']
    for kw in dangerous:
        if re.search(r'\b' + kw + r'\b', sql_upper):
            return False, f"SQL 包含禁止的写操作关键字: {kw}"
    return True, "OK"


def execute_sql(sql):
    """通过 beeline 执行 SQL，返回结果文本。"""
    try:
        cmd = f'docker exec ydsh-hive-server beeline -u "jdbc:hive2://localhost:10000" --silent=true --outputformat=table -e "{sql}"'
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
        return result.stdout.strip() or result.stderr.strip()
    except Exception as e:
        return f"执行失败: {e}"


# ============================================================
# 5. 规则引擎兜底（无 API Key 时，覆盖大部分常见业务问题）
# ============================================================
def rule_based_fallback(question):
    """关键词规则 → SQL，返回 SQL 或 None。"""
    q = question.strip()

    # ------ 1. 整体 KPI ------
    if any(k in q for k in ("整体", "核心指标", "总览", "全部指标", "KPI")):
        return "SELECT * FROM ydsh_ads.ads_kpi_overview"

    # ------ 2. 品类 ------
    if "品类" in q or "category" in q.lower():
        if any(k in q for k in ("排名", "top", "TOP", "前", "最高", "最低")):
            return "SELECT category, sales_amount AS gmv, order_cnt, quantity FROM ydsh_ads.ads_category_sales ORDER BY sales_amount DESC"
        return "SELECT category, sales_amount AS gmv, order_cnt, quantity FROM ydsh_ads.ads_category_sales ORDER BY sales_amount DESC"

    # ------ 3. 渠道 ------
    if "渠道" in q or "channel" in q.lower():
        return "SELECT channel, gmv, order_cnt, aov, gmv_ratio FROM ydsh_ads.ads_channel_sales ORDER BY gmv DESC"

    # ------ 4. 门店 ------
    if "门店" in q or "store" in q.lower():
        return "SELECT store_name, province, city, gmv, order_cnt, aov FROM ydsh_ads.ads_store_ranking ORDER BY gmv DESC"

    # ------ 5. 用户分层 ------
    if any(k in q for k in ("用户", "会员", "分层", "等级", "复购")):
        return "SELECT segment_type, segment_name, user_cnt, avg_gmv FROM ydsh_ads.ads_user_value_segment"

    # ------ 6. 日期范围 ------
    # 解析 2024年X月 / 2024-X / 2024年 / X月
    year_month = re.search(r"(\d{4})\s*年\s*(\d{1,2})\s*月", q) or re.search(r"(\d{4})-(\d{2})", q)
    year_only = re.search(r"(\d{4})\s*年", q)
    month_only = re.search(r"(\d{1,2})\s*月", q)

    if year_month:
        y, m = year_month.group(1), int(year_month.group(2))
        m2 = m + 1 if m < 12 else 1
        y2 = y if m < 12 else str(int(y) + 1)
        start = f"{y}-{m:02d}-01"
        end = f"{y2}-{m2:02d}-01"
        return f"SELECT order_date, gmv, order_cnt, user_cnt, aov FROM ydsh_ads.ads_daily_sales WHERE order_date >= '{start}' AND order_date < '{end}' ORDER BY order_date"

    if year_only:
        y = year_only.group(1)
        return f"SELECT order_date, gmv, order_cnt, user_cnt, aov FROM ydsh_ads.ads_daily_sales WHERE order_date >= '{y}-01-01' AND order_date < '{int(y)+1}-01-01' ORDER BY order_date"

    if month_only and not year_month:
        m = int(month_only.group(1))
        # 用最新一年有该月的数据
        return (f"SELECT order_date, gmv, order_cnt, user_cnt, aov FROM ydsh_ads.ads_daily_sales "
                f"WHERE MONTH(order_date) = {m} ORDER BY order_date")

    if any(k in q for k in ("每日", "每天", "日趋势", "日销售", "趋势")):
        return "SELECT order_date, gmv, order_cnt, user_cnt, aov FROM ydsh_ads.ads_daily_sales ORDER BY order_date"

    # ------ 7. 省份 / 区域 ------
    province_match = re.search(r"(广东|北京|上海|浙江|江苏|四川|湖北|山东|河南|湖南|福建|安徽|河北|辽宁|陕西|江西|重庆|天津)", q)
    if province_match:
        prov = province_match.group(1)
        return (f"SELECT o.order_date, ROUND(SUM(o.pay_amount),2) AS gmv, COUNT(o.order_id) AS order_cnt "
                f"FROM ydsh_dwd.dwd_order_fact o JOIN ydsh_dwd.dim_store s ON o.store_id = s.store_id "
                f"WHERE o.order_status='已完成' AND s.province='{prov}' GROUP BY o.order_date ORDER BY o.order_date")

    if any(k in q for k in ("省份", "省", "区域", "全国")):
        return (f"SELECT s.province, ROUND(SUM(o.pay_amount),2) AS gmv, COUNT(o.order_id) AS order_cnt "
                f"FROM ydsh_dwd.dwd_order_fact o JOIN ydsh_dwd.dim_store s ON o.store_id = s.store_id "
                f"WHERE o.order_status='已完成' GROUP BY s.province ORDER BY gmv DESC")

    # ------ 8. 支付方式 ------
    if any(k in q for k in ("支付", "付款", "微信", "支付宝", "银行卡", "货到付款")):
        return (f"SELECT pay_type, COUNT(*) AS order_cnt, ROUND(SUM(pay_amount),2) AS gmv, "
                f"ROUND(AVG(pay_amount),2) AS aov FROM ydsh_dwd.dwd_order_fact "
                f"WHERE order_status='已完成' GROUP BY pay_type ORDER BY gmv DESC")

    # ------ 9. 会员等级 ------
    if any(k in q for k in ("金卡", "银卡", "钻石", "普通会员", "会员等级")):
        # 从 ads_user_value_segment 或 JOIN
        return (f"SELECT u.member_level, COUNT(DISTINCT o.user_id) AS user_cnt, "
                f"ROUND(SUM(o.pay_amount),2) AS gmv, ROUND(AVG(o.pay_amount),2) AS aov "
                f"FROM ydsh_dwd.dwd_order_fact o JOIN ydsh_dwd.dim_user u ON o.user_id = u.user_id "
                f"WHERE o.order_status='已完成' GROUP BY u.member_level ORDER BY gmv DESC")

    # ------ 10. 订单状态 ------
    if any(k in q for k in ("订单状态", "已完成", "待支付", "已取消", "退款")):
        return (f"SELECT order_status, COUNT(*) AS order_cnt, ROUND(SUM(pay_amount),2) AS gmv "
                f"FROM ydsh_dwd.dwd_order_fact GROUP BY order_status ORDER BY order_cnt DESC")

    # ------ 11. TOP N 默认 ------
    if any(k in q for k in ("top", "TOP", "最高", "排名", "前几", "前5", "前十")):
        return ("SELECT category AS 维度, sales_amount AS 指标 FROM ydsh_ads.ads_category_sales "
                "ORDER BY sales_amount DESC LIMIT 10")

    # ------ 12. GMV 总量 ------
    if any(k in q for k in ("总销售额", "总GMV", "GMV总量", "销售额总计")):
        return "SELECT ROUND(SUM(pay_amount),2) AS gmv_total, COUNT(*) AS order_cnt FROM ydsh_dwd.dwd_order_fact WHERE order_status='已完成'"

    return None


def nl2sql(question, execute=False):
    """完整链路：问题 → SQL → 校验 → 执行。"""
    schema = load_schema()
    schema_text = build_schema_text(schema)

    sql = None
    source = None

    # 优先级：1) 大模型  2) 规则引擎  3) None
    try:
        sql = generate_sql(question, schema_text)
        if sql:
            source = "llm"
    except Exception as e:
        print(f"[LLM 调用失败，尝试规则引擎] {e}")

    if not sql:
        sql = rule_based_fallback(question)
        if sql:
            source = "rule"

    if not sql:
        return None, None  # 彻底没辙

    print(f"\n[来源: {source}]")
    print(f"[生成 SQL]\n{sql}")
    valid, msg = validate_sql(sql)
    print(f"[校验] {msg}")
    if not valid:
        return sql, None

    if execute:
        print("[执行中...]")
        result = execute_sql(sql)
        print(f"[执行结果]\n{result}")
        return sql, result
    return sql, None


# ============================================================
# 4. 主程序：测试典型问题
# ============================================================
if __name__ == '__main__':
    test_questions = [
        "2024年6月的总销售额是多少？",
        "销量最高的前5个品类是什么？",
        "广东省的销售额是多少？",
        "APP渠道的订单量和客单价是多少？",
        "金卡会员的总消费金额是多少？",
    ]

    print("=" * 70)
    print("NL2SQL 系统测试")
    print("=" * 70)

    for q in test_questions:
        print(f"\n{'─' * 60}")
        print(f"用户问题: {q}")
        sql, result = nl2sql(q, execute=True)
        if sql is None:
            print("（演示模式，已输出 Prompt）")
            break
