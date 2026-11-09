-- ============================================================
-- 第3周 子任务1：DWS 汇总层 ETL 加载
-- 从 ydsh_dwd 明细层聚合到 ydsh_dws 汇总层
-- 注意：只统计 order_status = '已完成' 的订单（GMV 口径：有效成交）
-- ============================================================

USE ydsh_dws;
SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;

-- ============================================================
-- 1. dws_sales_day：按天汇总
-- ============================================================
INSERT OVERWRITE TABLE dws_sales_day
SELECT
  order_date,
  ROUND(SUM(pay_amount), 2)                          AS gmv,
  COUNT(DISTINCT order_id)                            AS order_cnt,
  COUNT(DISTINCT user_id)                             AS user_cnt,
  ROUND(SUM(pay_amount) / COUNT(DISTINCT order_id), 2) AS aov
FROM ydsh_dwd.dwd_order_fact
WHERE order_status = '已完成'
GROUP BY order_date;

-- 验证（分开执行，避免 UNION ALL 类型不匹配）
SELECT COUNT(*) AS dws_sales_day_rows FROM dws_sales_day;
SELECT MIN(order_date) AS first_day, MAX(order_date) AS last_day FROM dws_sales_day;

-- ============================================================
-- 2. dws_sales_store_day：按天 × 门店汇总
-- ============================================================
INSERT OVERWRITE TABLE dws_sales_store_day
SELECT
  o.order_date,
  o.store_id,
  s.province,
  s.city,
  ROUND(SUM(o.pay_amount), 2)       AS gmv,
  COUNT(DISTINCT o.order_id)        AS order_cnt,
  COUNT(DISTINCT o.user_id)         AS user_cnt
FROM ydsh_dwd.dwd_order_fact o
JOIN ydsh_dwd.dim_store s ON o.store_id = s.store_id
WHERE o.order_status = '已完成'
GROUP BY o.order_date, o.store_id, s.province, s.city;

-- 验证
SELECT 'dws_sales_store_day 行数' AS item, COUNT(*) AS cnt FROM dws_sales_store_day;

-- ============================================================
-- 3. dws_sales_category_day：按天 × 品类汇总
-- 注：dwd_order_fact 无 product_id，必须走 dwd_order_item_fact JOIN dim_product
-- ============================================================
INSERT OVERWRITE TABLE dws_sales_category_day
SELECT
  f.order_date,
  p.category,
  ROUND(SUM(i.item_amount), 2)  AS sales_amount,
  COUNT(DISTINCT i.order_id)    AS order_cnt,
  SUM(i.quantity)               AS quantity
FROM ydsh_dwd.dwd_order_item_fact i
JOIN ydsh_dwd.dwd_order_fact f ON i.order_id = f.order_id
JOIN ydsh_dwd.dim_product p ON i.product_id = p.product_id
WHERE f.order_status = '已完成'
GROUP BY f.order_date, p.category;

-- 验证
SELECT 'dws_sales_category_day 行数' AS item, COUNT(*) AS cnt FROM dws_sales_category_day;

-- ============================================================
-- 4. dws_sales_channel_day：按天 × 渠道汇总
-- ============================================================
INSERT OVERWRITE TABLE dws_sales_channel_day
SELECT
  order_date,
  channel,
  ROUND(SUM(pay_amount), 2)       AS gmv,
  COUNT(DISTINCT order_id)        AS order_cnt,
  COUNT(DISTINCT user_id)         AS user_cnt
FROM ydsh_dwd.dwd_order_fact
WHERE order_status = '已完成'
GROUP BY order_date, channel;

-- 验证
SELECT 'dws_sales_channel_day 行数' AS item, COUNT(*) AS cnt FROM dws_sales_channel_day;

-- ============================================================
-- 5. dws_user_value：用户价值汇总
-- ============================================================
INSERT OVERWRITE TABLE dws_user_value
SELECT
  user_id,
  ROUND(SUM(pay_amount), 2)                          AS total_amount,
  COUNT(DISTINCT order_id)                            AS order_cnt,
  MIN(order_date)                                     AS first_order_date,
  MAX(order_date)                                     AS last_order_date,
  ROUND(SUM(pay_amount) / COUNT(DISTINCT order_id), 2) AS avg_amount
FROM ydsh_dwd.dwd_order_fact
WHERE order_status = '已完成'
GROUP BY user_id;

-- 验证
SELECT COUNT(*) AS dws_user_value_rows FROM dws_user_value;
SELECT COUNT(*) AS repurchase_users FROM dws_user_value WHERE order_cnt >= 2;
