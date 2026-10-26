-- ============================================================
-- 数据清洗（一）：重复值检测与去重
-- 目标表：dwd_order
-- ============================================================

USE ydsh_dwd;

-- ============================================================
-- 1. 重复值检测
-- ============================================================

-- 1.1 主键重复但内容不同的订单
SELECT order_id, COUNT(*) AS cnt
FROM ydsh_ods.ods_order
GROUP BY order_id
HAVING COUNT(*) > 1
ORDER BY cnt DESC
LIMIT 20;

-- 1.2 整行完全重复的订单（所有字段相同）
SELECT order_id, COUNT(*) AS cnt
FROM (
  SELECT order_id, user_id, store_id, order_date, order_time,
         pay_amount, discount_amount, pay_type, order_status, channel,
         COUNT(*) AS row_cnt
  FROM ydsh_ods.ods_order
  GROUP BY order_id, user_id, store_id, order_date, order_time,
           pay_amount, discount_amount, pay_type, order_status, channel
  HAVING COUNT(*) > 1
) t
GROUP BY order_id
ORDER BY cnt DESC;

-- ============================================================
-- 2. 去重策略
--    - 整行完全重复：直接去重
--    - 主键重复但内容不同：按 order_time 降序保留最新一条
-- ============================================================

-- 2.1 使用 ROW_NUMBER() 窗口函数去重
DROP TABLE IF EXISTS dwd_order;
CREATE TABLE dwd_order AS
SELECT
  order_id,
  user_id,
  store_id,
  order_date,
  order_time,
  pay_amount,
  discount_amount,
  pay_type,
  order_status,
  channel
FROM (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY order_id
      ORDER BY order_time DESC
    ) AS rn
  FROM ydsh_ods.ods_order
) t
WHERE rn = 1;

-- ============================================================
-- 3. 去重结果验证
-- ============================================================

-- 3.1 去重前后行数对比
SELECT
  (SELECT COUNT(*) FROM ydsh_ods.ods_order) AS before_dedup,
  (SELECT COUNT(*) FROM dwd_order) AS after_dedup,
  (SELECT COUNT(*) FROM ydsh_ods.ods_order) - (SELECT COUNT(*) FROM dwd_order) AS removed_rows;

-- 3.2 验证去重后 order_id 不再重复
SELECT order_id, COUNT(*) AS cnt
FROM dwd_order
GROUP BY order_id
HAVING COUNT(*) > 1;

-- 3.3 验证去重后总行数 = 唯一 order_id 数量
SELECT
  COUNT(*) AS total_rows,
  COUNT(DISTINCT order_id) AS distinct_order_ids
FROM dwd_order;

-- ============================================================
-- 4. ods_order_item 去重（如果有重复）
-- ============================================================

DROP TABLE IF EXISTS dwd_order_item;
CREATE TABLE dwd_order_item AS
SELECT
  item_id,
  order_id,
  product_id,
  -- quantity：异常值处理（<=0 或 >99 的设为 1）
  CASE WHEN quantity <= 0 OR quantity > 99 THEN 1 ELSE quantity END AS quantity,
  unit_price,
  discount
FROM (
  SELECT
    *,
    ROW_NUMBER() OVER (PARTITION BY item_id ORDER BY item_id) AS rn
  FROM ydsh_ods.ods_order_item
) t
WHERE rn = 1;

-- ============================================================
-- 5. ods_user_behavior 去重
-- ============================================================

DROP TABLE IF EXISTS dwd_user_behavior;
CREATE TABLE dwd_user_behavior AS
SELECT
  behavior_id,
  user_id,
  product_id,
  behavior_type,
  behavior_time,
  session_id
FROM (
  SELECT
    *,
    ROW_NUMBER() OVER (PARTITION BY behavior_id ORDER BY behavior_time DESC) AS rn
  FROM ydsh_ods.ods_user_behavior
) t
WHERE rn = 1;
