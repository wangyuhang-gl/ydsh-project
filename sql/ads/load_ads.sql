-- ============================================================
-- 第3周 子任务1：ADS 应用层 ETL 加载
-- 从 ydsh_dws 汇总层加工出面向业务的指标结果表
-- ============================================================

USE ydsh_ads;

-- ============================================================
-- 1. ads_kpi_overview：核心 KPI 总览
--    口径说明（与部署手册 TABLE 3 一致）：
--      GMV = 所有有效订单实付金额之和
--      订单量 = 去重订单数
--      客单价 AOV = GMV ÷ 订单量
--      活跃用户数 = 有下单行为的去重用户数
--      复购率 = 下单≥2次用户数 ÷ 下单用户数
-- ============================================================
INSERT OVERWRITE TABLE ads_kpi_overview
SELECT
  ROUND(SUM(gmv), 2)                                        AS gmv,
  SUM(order_cnt)                                            AS order_cnt,
  ROUND(SUM(gmv) / SUM(order_cnt), 2)                       AS aov,
  (SELECT COUNT(*) FROM ydsh_dws.dws_user_value)            AS active_users,
  ROUND(
    (SELECT COUNT(*) FROM ydsh_dws.dws_user_value WHERE order_cnt >= 2) * 1.0
    / (SELECT COUNT(*) FROM ydsh_dws.dws_user_value), 4
  )                                                         AS repurchase_rate,
  (SELECT COUNT(DISTINCT category) FROM ydsh_dws.dws_sales_category_day) AS category_cnt
FROM ydsh_dws.dws_sales_day;

-- 验证
SELECT * FROM ads_kpi_overview;

-- ============================================================
-- 2. ads_category_sales：品类销售排名
-- ============================================================
INSERT OVERWRITE TABLE ads_category_sales
SELECT
  category,
  ROUND(SUM(sales_amount), 2)                        AS sales_amount,
  SUM(order_cnt)                                     AS order_cnt,
  SUM(quantity)                                      AS quantity,
  ROUND(SUM(sales_amount) / SUM(order_cnt), 2)       AS avg_item_price
FROM ydsh_dws.dws_sales_category_day
GROUP BY category
ORDER BY sales_amount DESC;

-- 验证（TOP 5）
SELECT * FROM ads_category_sales ORDER BY sales_amount DESC LIMIT 5;

-- ============================================================
-- 3. ads_channel_sales：渠道销售分析（含 GMV 占比）
-- ============================================================
INSERT OVERWRITE TABLE ads_channel_sales
SELECT
  channel,
  ROUND(SUM(gmv), 2)                                              AS gmv,
  SUM(order_cnt)                                                  AS order_cnt,
  ROUND(SUM(gmv) / SUM(order_cnt), 2)                             AS aov,
  ROUND(SUM(gmv) / (SELECT SUM(gmv) FROM ydsh_dws.dws_sales_day), 4) AS gmv_ratio
FROM ydsh_dws.dws_sales_channel_day
GROUP BY channel
ORDER BY gmv DESC;

-- 验证
SELECT * FROM ads_channel_sales ORDER BY gmv DESC;

-- ============================================================
-- 4. ads_user_value_segment：用户价值分层
-- 分层规则（按累计消费金额的分位数）：
--   高价值  : total_amount >= P75
--   中高价值: P50 <= total_amount < P75
--   中低价值: P25 <= total_amount < P50
--   低价值  : total_amount < P25
-- ============================================================
WITH user_val AS (
  SELECT user_id, total_amount,
         percentile_approx(total_amount, 0.25) OVER () AS p25,
         percentile_approx(total_amount, 0.50) OVER () AS p50,
         percentile_approx(total_amount, 0.75) OVER () AS p75
  FROM ydsh_dws.dws_user_value
),
segmented AS (
  SELECT
    CASE
      WHEN total_amount >= p75 THEN '高价值'
      WHEN total_amount >= p50 THEN '中高价值'
      WHEN total_amount >= p25 THEN '中低价值'
      ELSE '低价值'
    END AS segment,
    total_amount
  FROM user_val
)
INSERT OVERWRITE TABLE ads_user_value_segment
SELECT
  segment,
  COUNT(*)                                                              AS user_cnt,
  ROUND(SUM(total_amount), 2)                                           AS total_amount,
  ROUND(AVG(total_amount), 2)                                           AS avg_amount,
  ROUND(COUNT(*) * 1.0 / (SELECT COUNT(*) FROM ydsh_dws.dws_user_value), 4) AS user_ratio,
  ROUND(SUM(total_amount) / (SELECT SUM(total_amount) FROM ydsh_dws.dws_user_value), 4) AS amount_ratio
FROM segmented
GROUP BY segment
ORDER BY total_amount DESC;

-- 验证
SELECT * FROM ads_user_value_segment;

-- ============================================================
-- 5. ads_daily_sales：销售日报（供时间序列分析）
-- ============================================================
INSERT OVERWRITE TABLE ads_daily_sales
SELECT
  d.order_date,
  d.gmv,
  d.order_cnt,
  d.user_cnt,
  d.aov,
  CASE pmod(datediff(d.order_date, '1970-01-05'), 7)
    WHEN 0 THEN '周一'
    WHEN 1 THEN '周二'
    WHEN 2 THEN '周三'
    WHEN 3 THEN '周四'
    WHEN 4 THEN '周五'
    WHEN 5 THEN '周六'
    WHEN 6 THEN '周日'
  END AS weekday
FROM ydsh_dws.dws_sales_day d
ORDER BY d.order_date;

-- 验证
SELECT COUNT(*) AS days FROM ads_daily_sales;

-- ============================================================
-- 6. ads_store_ranking：门店销售排名 TOP 20
-- ============================================================
INSERT OVERWRITE TABLE ads_store_ranking
SELECT
  store_id,
  province,
  city,
  ROUND(SUM(gmv), 2)        AS gmv,
  SUM(order_cnt)            AS order_cnt
FROM ydsh_dws.dws_sales_store_day
GROUP BY store_id, province, city
ORDER BY gmv DESC
LIMIT 20;

-- 验证
SELECT * FROM ads_store_ranking LIMIT 5;
