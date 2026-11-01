-- ============================================================
-- 第2周 子任务7：探索性数据分析（EDA）
-- 基于 DWD 层（事实表+维度表）做基础统计与多维度分析
-- ============================================================

USE ydsh_dwd;

-- ============================================================
-- 1. 核心 KPI：GMV / 订单量 / 用户数 / 客单价 AOV
-- ============================================================
SELECT
  COUNT(DISTINCT order_id)                AS order_cnt,      -- 订单量
  COUNT(DISTINCT user_id)                 AS user_cnt,       -- 下单用户数
  ROUND(SUM(pay_amount), 2)               AS gmv,            -- 成交总额
  ROUND(SUM(pay_amount)/COUNT(DISTINCT order_id), 2) AS aov  -- 客单价
FROM dwd_order_fact;

-- ============================================================
-- 2. 品类销售分布（需通过明细事实表关联商品维度）
-- ============================================================
SELECT
  p.category,
  COUNT(DISTINCT i.order_id) AS order_cnt,
  SUM(i.quantity)            AS qty,
  ROUND(SUM(i.item_amount), 2) AS sales,
  ROUND(SUM(i.item_amount) / COUNT(DISTINCT i.order_id), 2) AS avg_order_value
FROM dwd_order_item_fact i
JOIN dim_product p ON i.product_id = p.product_id
GROUP BY p.category
ORDER BY sales DESC;

-- ============================================================
-- 3. 渠道销售分布
-- ============================================================
SELECT
  channel,
  COUNT(DISTINCT order_id) AS order_cnt,
  ROUND(SUM(pay_amount), 2) AS sales,
  ROUND(SUM(pay_amount)/COUNT(DISTINCT order_id), 2) AS aov
FROM dwd_order_fact
GROUP BY channel
ORDER BY sales DESC;

-- ============================================================
-- 4. 订单状态分布
-- ============================================================
SELECT
  order_status,
  COUNT(DISTINCT order_id) AS order_cnt,
  ROUND(COUNT(DISTINCT order_id) * 100.0 / SUM(COUNT(DISTINCT order_id)) OVER(), 2) AS pct
FROM dwd_order_fact
GROUP BY order_status
ORDER BY order_cnt DESC;

-- ============================================================
-- 5. 窗口函数：用户累计消费金额（按下单时间排序）
-- ============================================================
SELECT
  user_id,
  order_id,
  order_date,
  pay_amount,
  ROUND(SUM(pay_amount) OVER (
    PARTITION BY user_id
    ORDER BY order_timestamp
    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
  ), 2) AS cumulative_amount
FROM dwd_order_fact
ORDER BY user_id, order_timestamp
LIMIT 30;

-- ============================================================
-- 6. 窗口函数：用户消费排名（按消费总额降序）
-- ============================================================
SELECT
  user_id,
  total_amount,
  RANK() OVER (ORDER BY total_amount DESC) AS rank_by_amount,
  DENSE_RANK() OVER (ORDER BY total_amount DESC) AS dense_rank
FROM (
  SELECT user_id, ROUND(SUM(pay_amount), 2) AS total_amount
  FROM dwd_order_fact
  GROUP BY user_id
) t
ORDER BY total_amount DESC
LIMIT 20;

-- ============================================================
-- 7. 各省份销售分布
-- ============================================================
SELECT
  u.province,
  COUNT(DISTINCT o.order_id) AS order_cnt,
  COUNT(DISTINCT o.user_id) AS user_cnt,
  ROUND(SUM(o.pay_amount), 2) AS sales
FROM dwd_order_fact o
JOIN dim_user u ON o.user_id = u.user_id
GROUP BY u.province
ORDER BY sales DESC
LIMIT 15;

-- ============================================================
-- 8. 会员等级消费对比
-- ============================================================
SELECT
  u.member_level,
  COUNT(DISTINCT o.order_id) AS order_cnt,
  COUNT(DISTINCT o.user_id) AS user_cnt,
  ROUND(SUM(o.pay_amount), 2) AS sales,
  ROUND(SUM(o.pay_amount)/COUNT(DISTINCT o.user_id), 2) AS arpu
FROM dwd_order_fact o
JOIN dim_user u ON o.user_id = u.user_id
GROUP BY u.member_level
ORDER BY sales DESC;
