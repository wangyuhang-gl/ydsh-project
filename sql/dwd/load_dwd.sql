-- ============================================================
-- 第2周 子任务6：DWD 层 ETL 加载脚本
-- 将清洗后的 dwd_* 表数据加载到维度表 + 事实表（分区表/分桶表）
-- 注意：动态分区需设置非严格模式；分桶表需设置 enforce bucketing
-- ============================================================

USE ydsh_dwd;

-- ============================================================
-- 0. 参数设置
-- ============================================================
SET hive.exec.dynamic.partition=true;
SET hive.exec.dynamic.partition.mode=nonstrict;
SET hive.exec.max.dynamic.partitions=2000;
SET hive.exec.max.dynamic.partitions.pernode=2000;
SET hive.enforce.bucketing=true;

-- ============================================================
-- 1. 加载 dim_user（用户维度）
-- ============================================================
INSERT OVERWRITE TABLE dim_user
SELECT user_id, user_name, gender, age, city, province, region,
       member_level, register_date
FROM dwd_user;

-- ============================================================
-- 2. 加载 dim_product（商品维度）
-- ============================================================
INSERT OVERWRITE TABLE dim_product
SELECT product_id, product_name, category, sub_category, brand,
       price, cost, status, launch_date
FROM dwd_product;

-- ============================================================
-- 3. 加载 dim_store（门店维度）
-- ============================================================
INSERT OVERWRITE TABLE dim_store
SELECT store_id, store_name, province, city, district, address,
       open_date, area, manager
FROM ydsh_ods.ods_store;

-- ============================================================
-- 4. 加载 dim_date（时间维度，从订单日期生成）
-- ============================================================
INSERT OVERWRITE TABLE dim_date
SELECT DISTINCT
  order_date AS date_id,
  CAST(substr(order_date,1,4) AS INT) AS year,
  CAST(substr(order_date,6,2) AS INT) AS quarter,
  CAST(substr(order_date,6,2) AS INT) AS month,
  CAST(substr(order_date,9,2) AS INT) AS day,
  CAST(weekofyear(order_date) AS INT) AS week_of_year,
  -- Hive 的 dayofweek: 1=周日, 2=周一, ..., 7=周六
  -- 转换为 1=周一 ... 7=周日
  CASE WHEN pmod(dayofweek(order_date)-2, 7)+1 = 0 THEN 7
       ELSE pmod(dayofweek(order_date)-2, 7)+1 END AS day_of_week,
  CASE WHEN dayofweek(order_date) IN (1, 7) THEN '是' ELSE '否' END AS is_weekend
FROM dwd_order;

-- 验证维度表行数
SELECT 'dim_user' AS tbl, COUNT(*) AS cnt FROM dim_user
UNION ALL SELECT 'dim_product', COUNT(*) FROM dim_product
UNION ALL SELECT 'dim_store', COUNT(*) FROM dim_store
UNION ALL SELECT 'dim_date', COUNT(*) FROM dim_date;

-- ============================================================
-- 5. 加载 dwd_order_fact（订单事实表，动态分区）
--    分区字段 order_date 必须放在 SELECT 列表的最后
-- ============================================================
INSERT OVERWRITE TABLE dwd_order_fact PARTITION (order_date)
SELECT
  order_id,
  user_id,
  store_id,
  order_timestamp,
  pay_amount,
  discount_amount,
  pay_type,
  order_status,
  channel,
  order_date    -- 分区字段，放最后
FROM dwd_order;

-- 验证分区
SHOW PARTITIONS dwd_order_fact;
SELECT COUNT(*) AS fact_rows, COUNT(DISTINCT order_id) AS distinct_orders FROM dwd_order_fact;

-- ============================================================
-- 6. 加载 dwd_order_item_fact（订单明细事实表，分桶）
-- ============================================================
INSERT OVERWRITE TABLE dwd_order_item_fact
SELECT order_id, product_id, quantity, unit_price, discount, item_amount
FROM dwd_order_item;

-- 验证
SELECT COUNT(*) AS item_rows, SUM(item_amount) AS total_item_amount
FROM dwd_order_item_fact;
