# -*- coding: utf-8 -*-
"""
第3周 子任务2：时间序列分析与预测建模
功能：
  1. 从 Hive 导出的每日销售 CSV 读取数据
  2. 趋势分解（移动平均 MA7 / MA30）
  3. 同比/环比分析（环比 MoM，同比因仅 1 年数据用周同比替代）
  4. 特征工程（滞后特征 lag1~lag7、滑动窗口 ma7、星期几、月份）
  5. 线性回归 + 随机森林 两种模型对比
  6. 预测未来 7 天 GMV
  7. 评估 MAE / MAPE
  8. 输出可视化图表与预测结果
"""
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

# 中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

BASE = r'C:\Users\86157\PyCharmMiscProject\python'
CSV = os.path.join(BASE, 'daily_sales_export', '000000_0')
OUT_DIR = os.path.join(BASE, 'forecast_output')
os.makedirs(OUT_DIR, exist_ok=True)

# ---------- 1. 读取数据 ----------
df = pd.read_csv(CSV, header=None,
                 names=['order_date', 'gmv', 'order_cnt', 'user_cnt', 'aov', 'weekday'])
df['order_date'] = pd.to_datetime(df['order_date'])
df = df.sort_values('order_date').reset_index(drop=True)
print(f"数据范围: {df['order_date'].min().date()} ~ {df['order_date'].max().date()}, 共 {len(df)} 天")
print(f"GMV 总计: {df['gmv'].sum():,.2f}")

# ---------- 2. 趋势分解（移动平均） ----------
df['ma7'] = df['gmv'].rolling(7).mean()
df['ma30'] = df['gmv'].rolling(30).mean()

# 环比增长率（日环比）
df['mom_pct'] = df['gmv'].pct_change() * 100

# 周同比：与 7 天前对比（因仅 1 年数据，无年度同比）
df['week_yoy_pct'] = df['gmv'].pct_change(7) * 100

# ---------- 3. 可视化：原始序列 + 移动平均 ----------
fig, ax = plt.subplots(figsize=(14, 5))
ax.plot(df['order_date'], df['gmv'], label='日 GMV', alpha=0.5, linewidth=0.8)
ax.plot(df['order_date'], df['ma7'], label='7 日移动平均', linewidth=1.5)
ax.plot(df['order_date'], df['ma30'], label='30 日移动平均', linewidth=1.5)
ax.set_title('每日 GMV 趋势与移动平均')
ax.set_xlabel('日期')
ax.set_ylabel('GMV（元）')
ax.legend()
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, '01_gmv_trend.png'), dpi=120)
plt.close()

# ---------- 4. 特征工程 ----------
df['lag1'] = df['gmv'].shift(1)
df['lag2'] = df['gmv'].shift(2)
df['lag7'] = df['gmv'].shift(7)
df['ma7_lag1'] = df['ma7'].shift(1)   # 用前一日的 MA7 预测当日（避免泄漏）
df['dayofweek'] = df['order_date'].dt.dayofweek
df['month'] = df['order_date'].dt.month
df['is_weekend'] = (df['dayofweek'] >= 5).astype(int)

# 丢弃含 NaN 的行（前 7 天因 lag7 缺失）
df_model = df.dropna().reset_index(drop=True)

features = ['lag1', 'lag2', 'lag7', 'ma7_lag1', 'dayofweek', 'month', 'is_weekend']
X = df_model[features]
y = df_model['gmv']

# 按时间顺序划分：前 80% 训练，后 20% 测试
split = int(len(df_model) * 0.8)
X_train, X_test = X.iloc[:split], X.iloc[split:]
y_train, y_test = y.iloc[:split], y.iloc[split:]

# ---------- 5. 模型 1：线性回归 ----------
lr = LinearRegression()
lr.fit(X_train, y_train)
y_pred_lr = lr.predict(X_test)
mae_lr = mean_absolute_error(y_test, y_pred_lr)
mape_lr = np.mean(np.abs((y_test - y_pred_lr) / y_test)) * 100
# 鲁棒 MAPE：排除 GMV < 10 万的异常低值日（这些日会导致百分比误差爆炸）
mask_lr = y_test > 100000
mape_lr_robust = np.mean(np.abs((y_test[mask_lr] - y_pred_lr[mask_lr]) / y_test[mask_lr])) * 100 if mask_lr.sum() > 0 else np.nan
print(f"\n[线性回归] MAE={mae_lr:,.2f}, MAPE={mape_lr:.2f}%, 鲁棒MAPE(剔除<10万)={mape_lr_robust:.2f}%")

# ---------- 6. 模型 2：随机森林 ----------
rf = RandomForestRegressor(n_estimators=100, max_depth=8, random_state=42, n_jobs=-1)
rf.fit(X_train, y_train)
y_pred_rf = rf.predict(X_test)
mae_rf = mean_absolute_error(y_test, y_pred_rf)
mape_rf = np.mean(np.abs((y_test - y_pred_rf) / y_test)) * 100
mask_rf = y_test > 100000
mape_rf_robust = np.mean(np.abs((y_test[mask_rf] - y_pred_rf[mask_rf]) / y_test[mask_rf])) * 100 if mask_rf.sum() > 0 else np.nan
print(f"[随机森林] MAE={mae_rf:,.2f}, MAPE={mape_rf:.2f}%, 鲁棒MAPE(剔除<10万)={mape_rf_robust:.2f}%")

# ---------- 7. 可视化：真实值 vs 预测值 ----------
fig, ax = plt.subplots(figsize=(14, 5))
test_dates = df_model['order_date'].iloc[split:]
ax.plot(test_dates, y_test, label='真实 GMV', alpha=0.7)
ax.plot(test_dates, y_pred_lr, label=f'线性回归预测 (MAPE={mape_lr:.1f}%)', alpha=0.8)
ax.plot(test_dates, y_pred_rf, label=f'随机森林预测 (MAPE={mape_rf:.1f}%)', alpha=0.8)
ax.set_title('测试集：真实 GMV vs 模型预测')
ax.set_xlabel('日期')
ax.set_ylabel('GMV（元）')
ax.legend()
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, '02_prediction_comparison.png'), dpi=120)
plt.close()

# ---------- 8. 预测未来 7 天 ----------
# 选择鲁棒 MAPE 较低的模型做未来预测
best_model = rf if mape_rf_robust < mape_lr_robust else lr
best_name = '随机森林' if mape_rf_robust < mape_lr_robust else '线性回归'
print(f"\n选择较优模型: {best_name}（按鲁棒MAPE）")

last_7 = df['gmv'].tail(7).values
last_ma7 = df['ma7'].iloc[-1]
last_date = df['order_date'].iloc[-1]

future_predictions = []
current_gmv_series = list(df['gmv'].values)  # 用于滚动计算 lag

for i in range(1, 8):
    next_date = last_date + pd.Timedelta(days=i)
    feat = pd.DataFrame([{
        'lag1': current_gmv_series[-1],
        'lag2': current_gmv_series[-2],
        'lag7': current_gmv_series[-7],
        'ma7_lag1': np.mean(current_gmv_series[-7:]),
        'dayofweek': next_date.dayofweek,
        'month': next_date.month,
        'is_weekend': int(next_date.dayofweek >= 5),
    }])
    pred = best_model.predict(feat[features])[0]
    future_predictions.append({
        'date': next_date.strftime('%Y-%m-%d'),
        'weekday': ['周一','周二','周三','周四','周五','周六','周日'][next_date.dayofweek],
        'predicted_gmv': round(pred, 2)
    })
    current_gmv_series.append(pred)

fut_df = pd.DataFrame(future_predictions)
print("\n未来 7 天 GMV 预测:")
print(fut_df.to_string(index=False))

# ---------- 9. 可视化：未来预测 ----------
fig, ax = plt.subplots(figsize=(14, 5))
hist = df.tail(30)
ax.plot(hist['order_date'], hist['gmv'], label='历史 GMV（近 30 天）', marker='o')
fut_dates = pd.to_datetime(fut_df['date'])
ax.plot(fut_dates, fut_df['predicted_gmv'], label='预测 GMV（未来 7 天）',
        marker='s', linestyle='--', color='red')
ax.set_title(f'GMV 预测（{best_name}）')
ax.set_xlabel('日期')
ax.set_ylabel('GMV（元）')
ax.legend()
plt.xticks(rotation=30)
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, '03_future_forecast.png'), dpi=120)
plt.close()

# ---------- 10. 特征重要性（随机森林） ----------
if hasattr(rf, 'feature_importances_'):
    fig, ax = plt.subplots(figsize=(10, 4))
    imp = pd.Series(rf.feature_importances_, index=features).sort_values()
    ax.barh(imp.index, imp.values)
    ax.set_title('随机森林特征重要性')
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, '04_feature_importance.png'), dpi=120)
    plt.close()

# ---------- 11. 输出汇总结果 ----------
result = {
    'data_range': f"{df['order_date'].min().date()} ~ {df['order_date'].max().date()}",
    'total_days': len(df),
    'total_gmv': round(df['gmv'].sum(), 2),
    'avg_daily_gmv': round(df['gmv'].mean(), 2),
    'lr_mae': round(mae_lr, 2),
    'lr_mape': round(mape_lr, 2),
    'lr_mape_robust': round(mape_lr_robust, 2),
    'rf_mae': round(mae_rf, 2),
    'rf_mape': round(mape_rf, 2),
    'rf_mape_robust': round(mape_rf_robust, 2),
    'best_model': best_name,
    'future_forecast': future_predictions,
}
import json
with open(os.path.join(OUT_DIR, 'forecast_result.json'), 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(f"\n图表与结果已保存到: {OUT_DIR}")
print("完成。")
