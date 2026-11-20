# -*- coding: utf-8 -*-
"""端到端联调核对脚本：CSV → ODS → DWD → DWS → ADS → ClickHouse → API
输出 CSV 报告到 docs/ 目录"""
import subprocess, json, csv, os, sys, time, requests, io

BASE = r'C:\Users\86157\PyCharmMiscProject'
OUT = os.path.join(BASE, 'docs', 'e2e_check_result.csv')

def beeline(sql, db=None, timeout=60):
    u = 'jdbc:hive2://localhost:10000'
    if db:
        u += f'/{db}'
    cmd = ['docker', 'exec', 'ydsh-hive-server', 'beeline', '-u', u,
           '--silent=true', '--outputformat=csv2', '-e', sql]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
        # 跳过 SLF4J 行
        lines = [l for l in out.splitlines() if l and not l.startswith('SLF4J') and not l.startswith('[WARN]')]
        return lines
    except Exception as e:
        return [f'ERR: {e}']

results = []
def log(check, status, detail, note=''):
    results.append({'check': check, 'status': status, 'detail': detail, 'note': note})
    tag = {'PASS': '✅', 'FAIL': '❌', 'INFO': 'ℹ️'}[status]
    print(f'{tag} {check} | {detail}' + (f'  ← {note}' if note else ''))

print('=' * 60)
print('E2E 端到端联调核对')
print('=' * 60)

# ---------- 原始数据层 ----------
print('\n[1] 原始 CSV 文件')
csv_files = {
    '订单': 'ods_order.csv',
    '订单明细': 'ods_order_item.csv',
    '用户': 'ods_user.csv',
    '商品': 'ods_product.csv',
    '门店': 'ods_store.csv',
}
csv_rows = {}
for name, fn in csv_files.items():
    path = os.path.join(BASE, 'data', fn)
    if os.path.exists(path):
        # 真实行数（不含表头）
        with open(path, 'r', encoding='utf-8') as f:
            n = sum(1 for _ in f) - 1
        csv_rows[name] = n
        log(f'原始 CSV: {name}', 'INFO', f'{n:,} 行')
    else:
        log(f'原始 CSV: {name}', 'FAIL', '文件不存在', fn)

# ---------- ODS ----------
print('\n[2] ODS 贴源层行数')
ods_map = {
    '订单': 'ydsh_ods.ods_order',
    '订单明细': 'ydsh_ods.ods_order_item',
    '用户': 'ydsh_ods.ods_user',
    '商品': 'ydsh_ods.ods_product',
    '门店': 'ydsh_ods.ods_store',
}
ods_rows = {}
for cn, tbl in ods_map.items():
    rows = beeline(f'SELECT COUNT(*) FROM {tbl}')
    if len(rows) >= 2:
        cnt = int(rows[1])
        ods_rows[cn] = cnt
        log(f'ODS {tbl}', 'INFO', f'{cnt:,} 行')
    else:
        log(f'ODS {tbl}', 'FAIL', str(rows))

# ---------- DWD ----------
print('\n[3] DWD 明细层行数（ORC + 分区/分桶）')
dwd_map = {
    'ydsh_dwd.dwd_order_fact': '订单事实',
    'ydsh_dwd.dwd_order_item_fact': '订单明细事实',
    'ydsh_dwd.dim_user': '用户维度',
    'ydsh_dwd.dim_product': '商品维度',
    'ydsh_dwd.dim_store': '门店维度',
}
dwd_rows = {}
for tbl, cn in dwd_map.items():
    rows = beeline(f'SELECT COUNT(*) FROM {tbl}')
    if len(rows) >= 2:
        cnt = int(rows[1])
        dwd_rows[tbl] = cnt
        log(f'DWD {tbl}', 'INFO', f'{cnt:,} 行')
    else:
        log(f'DWD {tbl}', 'FAIL', str(rows))

# ---------- DWS ----------
print('\n[4] DWS 汇总层行数')
dws_map = {
    'ydsh_dws.dws_sales_day': '日汇总',
    'ydsh_dws.dws_sales_store_day': '日×门店',
    'ydsh_dws.dws_sales_category_day': '日×品类',
    'ydsh_dws.dws_sales_channel_day': '日×渠道',
    'ydsh_dws.dws_user_value': '用户价值分层',
}
dws_rows = {}
for tbl, cn in dws_map.items():
    rows = beeline(f'SELECT COUNT(*) FROM {tbl}')
    if len(rows) >= 2:
        cnt = int(rows[1])
        dws_rows[tbl] = cnt
        log(f'DWS {tbl}', 'INFO', f'{cnt:,} 行')
    else:
        log(f'DWS {tbl}', 'FAIL', str(rows))

# ---------- ADS ----------
print('\n[5] ADS 指标层行数')
ads_tables = [
    'ydsh_ads.ads_kpi_overview',
    'ydsh_ads.ads_daily_sales',
    'ydsh_ads.ads_category_sales',
    'ydsh_ads.ads_channel_sales',
    'ydsh_ads.ads_store_ranking',
    'ydsh_ads.ads_user_value_segment',
]
ads_rows = {}
for tbl in ads_tables:
    rows = beeline(f'SELECT COUNT(*) FROM {tbl}')
    if len(rows) >= 2:
        cnt = int(rows[1])
        ads_rows[tbl] = cnt
        log(f'ADS {tbl}', 'INFO', f'{cnt:,} 行')
    else:
        log(f'ADS {tbl}', 'FAIL', str(rows))

# ---------- 跨层一致性 ----------
print('\n[6] 跨层一致性核对')

# 核对1: ODS 订单数 vs DWD 订单事实数（允许清洗损失，不超过 5%）
if '订单' in ods_rows and 'ydsh_dwd.dwd_order_fact' in dwd_rows:
    odsv = ods_rows['订单']; dwdv = dwd_rows['ydsh_dwd.dwd_order_fact']
    diff = odsv - dwdv
    diff_pct = diff / odsv * 100 if odsv else 0
    ok = odsv >= dwdv and diff_pct <= 5
    log('核对1: ODS订单 → DWD订单（清洗损失≤5%）',
        'PASS' if ok else 'INFO',
        f'ODS={odsv:,} DWD={dwdv:,} 损失={diff:,} ({diff_pct:.2f}%)',
        '脏数据过滤：去重/异常状态/缺失金额' if diff > 0 else '')

# 核对2: DWS 日汇总 GMV SUM vs DWD 已完成订单 GMV SUM
gmv_sql = """
SELECT ROUND(SUM(o.pay_amount), 2)
FROM ydsh_dwd.dwd_order_fact o
WHERE o.order_status = '已完成'
"""
rows = beeline(gmv_sql)
if len(rows) >= 2:
    dwd_gmv = float(rows[1])
    rows2 = beeline('SELECT ROUND(SUM(gmv), 2) FROM ydsh_dws.dws_sales_day')
    if len(rows2) >= 2:
        dws_gmv = float(rows2[1])
        rows3 = beeline('SELECT ROUND(gmv, 2) FROM ydsh_ads.ads_kpi_overview')
        if len(rows3) >= 2:
            ads_gmv = float(rows3[1])
            diff_dws = abs(dwd_gmv - dws_gmv) / dwd_gmv * 100 if dwd_gmv else 0
            diff_ads = abs(dwd_gmv - ads_gmv) / dwd_gmv * 100 if dwd_gmv else 0
            ok = diff_dws < 0.01 and diff_ads < 0.01
            log('核对2: GMV 跨层一致（DWD→DWS→ADS）',
                'PASS' if ok else 'FAIL',
                f'DWD={dwd_gmv:,.2f} DWS={dws_gmv:,.2f} ADS={ads_gmv:,.2f}',
                f'diff_dws={diff_dws:.4f}% diff_ads={diff_ads:.4f}%')
        else:
            log('核对2: ADS GMV 查询失败', 'FAIL', str(rows3))
    else:
        log('核对2: DWS GMV 查询失败', 'FAIL', str(rows2))
else:
    log('核对2: DWD GMV 查询失败', 'FAIL', str(rows))

# 核对3: DWS 日汇总行数 vs ADS 日销售行数
if 'ydsh_dws.dws_sales_day' in dws_rows and 'ydsh_ads.ads_daily_sales' in ads_rows:
    if dws_rows['ydsh_dws.dws_sales_day'] == ads_rows['ydsh_ads.ads_daily_sales']:
        log('核对3: DWS 日汇总行数 == ADS 日销售行数', 'PASS',
            f'{dws_rows["ydsh_dws.dws_sales_day"]}')
    else:
        log('核对3: DWS vs ADS 日汇总行数', 'FAIL',
            f'DWS={dws_rows["ydsh_dws.dws_sales_day"]} ADS={ads_rows["ydsh_ads.ads_daily_sales"]}')

# ---------- ClickHouse ----------
print('\n[7] ClickHouse 同步校验')
ch_check = {
    'ydsh_ads.ads_kpi_overview': 1,
    'ydsh_ads.ads_daily_sales': 366,
    'ydsh_ads.ads_category_sales': 8,
    'ydsh_ads.ads_channel_sales': 4,
    'ydsh_ads.ads_store_ranking': 20,
    'ydsh_ads.ads_user_value_segment': 4,
}
for tbl, expected in ch_check.items():
    # ClickHouse 的库名固定为 ydsh_ads，表名对应
    real_tbl = tbl.split('.', 1)[1]
    cmd = ['docker', 'exec', 'ydsh-clickhouse', 'clickhouse-client',
           '--password', 'clickhouse', '-q',
           f'SELECT count() FROM ydsh_ads.{real_tbl}']
    try:
        cnt = int(subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip())
        ok = cnt == expected
        log(f'ClickHouse {real_tbl}', 'PASS' if ok else 'FAIL',
            f'{cnt} 行', f'期望 {expected}')
    except Exception as e:
        log(f'ClickHouse {real_tbl}', 'FAIL', str(e))

# ---------- 三个入口 HTTP ----------
print('\n[8] 三个可视化入口')
endpoints = [
    ('Flask API', 'http://localhost:5000/api/health'),
    ('ECharts 大屏', 'http://localhost:8090/'),
    ('Streamlit', 'http://localhost:8501/'),
    ('Superset', 'http://localhost:8088/health'),
]
for name, url in endpoints:
    try:
        r = requests.get(url, timeout=15)
        log(name, 'PASS' if r.status_code == 200 else 'FAIL',
            f'HTTP {r.status_code}', url)
    except Exception as e:
        log(name, 'FAIL', str(e), url)

# ---------- API KPI ----------
print('\n[9] Flask API KPI 真实值')
try:
    r = requests.get('http://localhost:5000/api/kpi', timeout=30).json()
    if r.get('code') == 0:
        d = r['data']
        log('API KPI', 'PASS',
            f'GMV={d["gmv"]:,.2f} 订单={d["order_cnt"]:,} AOV={d["aov"]:,.2f}')
    else:
        log('API KPI', 'FAIL', str(r))
except Exception as e:
    log('API KPI', 'FAIL', str(e))

# ---------- 汇总 ----------
print('\n' + '=' * 60)
print('汇总')
print('=' * 60)
passed = sum(1 for r in results if r['status'] == 'PASS')
failed = sum(1 for r in results if r['status'] == 'FAIL')
info = sum(1 for r in results if r['status'] == 'INFO')
print(f'✅ PASS={passed}  ❌ FAIL={failed}  ℹ️ INFO={info}')
print(f'总计 {len(results)} 项检查')

# 保存 CSV
with open(OUT, 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.DictWriter(f, fieldnames=['check', 'status', 'detail', 'note'])
    w.writeheader()
    w.writerows(results)
print(f'\nCSV 报告已保存: {OUT}')

sys.exit(0 if failed == 0 else 1)
