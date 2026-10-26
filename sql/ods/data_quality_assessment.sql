-- ============================================================
-- 数据质量预评估脚本（五维度）
-- 维度：完整性、唯一性、有效性、一致性、准确性
-- ============================================================

USE ydsh_ods;

-- ============================================================
-- 1. 完整性：字段空值率
-- ============================================================

-- ods_user 空值统计
SELECT
  'ods_user' AS table_name,
  COUNT(*) AS total_rows,
  SUM(CASE WHEN gender IS NULL OR gender='' THEN 1 ELSE 0 END) AS gender_null,
  SUM(CASE WHEN age IS NULL THEN 1 ELSE 0 END) AS age_null,
  SUM(CASE WHEN email IS NULL OR email='' THEN 1 ELSE 0 END) AS email_null,
  SUM(CASE WHEN member_level IS NULL OR member_level='' THEN 1 ELSE 0 END) AS member_level_null
FROM ods_user;

-- ods_product 空值统计
SELECT
  'ods_product' AS table_name,
  COUNT(*) AS total_rows,
  SUM(CASE WHEN launch_date IS NULL OR launch_date='' THEN 1 ELSE 0 END) AS launch_date_null,
  SUM(CASE WHEN price IS NULL THEN 1 ELSE 0 END) AS price_null
FROM ods_product;

-- ods_order 空值统计
SELECT
  'ods_order' AS table_name,
  COUNT(*) AS total_rows,
  SUM(CASE WHEN pay_amount IS NULL THEN 1 ELSE 0 END) AS pay_amount_null,
  SUM(CASE WHEN order_status IS NULL OR order_status='' THEN 1 ELSE 0 END) AS order_status_null,
  SUM(CASE WHEN pay_type IS NULL OR pay_type='' THEN 1 ELSE 0 END) AS pay_type_null
FROM ods_order;

-- ods_order_item 空值统计
SELECT
  'ods_order_item' AS table_name,
  COUNT(*) AS total_rows,
  SUM(CASE WHEN quantity IS NULL THEN 1 ELSE 0 END) AS quantity_null,
  SUM(CASE WHEN unit_price IS NULL THEN 1 ELSE 0 END) AS unit_price_null
FROM ods_order_item;

-- ods_user_behavior 空值统计
SELECT
  'ods_user_behavior' AS table_name,
  COUNT(*) AS total_rows,
  SUM(CASE WHEN behavior_type IS NULL OR behavior_type='' THEN 1 ELSE 0 END) AS behavior_type_null,
  SUM(CASE WHEN user_id IS NULL OR user_id='' THEN 1 ELSE 0 END) AS user_id_null
FROM ods_user_behavior;

-- ============================================================
-- 2. 唯一性：主键重复率
-- ============================================================

-- ods_user 主键重复
SELECT 'ods_user.user_id' AS pk, COUNT(*) AS duplicate_cnt
FROM (
  SELECT user_id, COUNT(*) AS c FROM ods_user GROUP BY user_id HAVING COUNT(*) > 1
) t;

-- ods_order 主键重复（重点：约 600 条重复）
SELECT 'ods_order.order_id' AS pk, COUNT(*) AS duplicate_groups,
       SUM(c) AS duplicate_rows
FROM (
  SELECT order_id, COUNT(*) AS c FROM ods_order GROUP BY order_id HAVING COUNT(*) > 1
) t;

-- ods_order_item 主键重复
SELECT 'ods_order_item.item_id' AS pk, COUNT(*) AS duplicate_cnt
FROM (
  SELECT item_id, COUNT(*) AS c FROM ods_order_item GROUP BY item_id HAVING COUNT(*) > 1
) t;

-- ods_product 主键重复
SELECT 'ods_product.product_id' AS pk, COUNT(*) AS duplicate_cnt
FROM (
  SELECT product_id, COUNT(*) AS c FROM ods_product GROUP BY product_id HAVING COUNT(*) > 1
) t;

-- ods_store 主键重复
SELECT 'ods_store.store_id' AS pk, COUNT(*) AS duplicate_cnt
FROM (
  SELECT store_id, COUNT(*) AS c FROM ods_store GROUP BY store_id HAVING COUNT(*) > 1
) t;

-- ods_user_behavior 主键重复
SELECT 'ods_user_behavior.behavior_id' AS pk, COUNT(*) AS duplicate_cnt
FROM (
  SELECT behavior_id, COUNT(*) AS c FROM ods_user_behavior GROUP BY behavior_id HAVING COUNT(*) > 1
) t;

-- ============================================================
-- 3. 有效性：枚举取值合法性
-- ============================================================

-- ods_user.gender 取值分布
SELECT gender, COUNT(*) AS cnt FROM ods_user GROUP BY gender ORDER BY cnt DESC;

-- ods_user.member_level 取值分布
SELECT member_level, COUNT(*) AS cnt FROM ods_user GROUP BY member_level ORDER BY cnt DESC;

-- ods_order.pay_type 取值分布
SELECT pay_type, COUNT(*) AS cnt FROM ods_order GROUP BY pay_type ORDER BY cnt DESC;

-- ods_order.order_status 取值分布
SELECT order_status, COUNT(*) AS cnt FROM ods_order GROUP BY order_status ORDER BY cnt DESC;

-- ods_order.channel 取值分布
SELECT channel, COUNT(*) AS cnt FROM ods_order GROUP BY channel ORDER BY cnt DESC;

-- ods_product.status 取值分布
SELECT status, COUNT(*) AS cnt FROM ods_product GROUP BY status ORDER BY cnt DESC;

-- ods_user_behavior.behavior_type 取值分布
SELECT behavior_type, COUNT(*) AS cnt FROM ods_user_behavior GROUP BY behavior_type ORDER BY cnt DESC;

-- ============================================================
-- 4. 一致性：格式是否统一
-- ============================================================

-- 日期格式不一致检查（ods_user.register_date）
SELECT
  SUM(CASE WHEN register_date RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN 1 ELSE 0 END) AS fmt_dash,
  SUM(CASE WHEN register_date RLIKE '^[0-9]{4}/[0-9]{2}/[0-9]{2}$' THEN 1 ELSE 0 END) AS fmt_slash,
  SUM(CASE WHEN register_date RLIKE '^[0-9]{8}$' THEN 1 ELSE 0 END) AS fmt_compact,
  SUM(CASE WHEN register_date IS NULL OR register_date='' THEN 1 ELSE 0 END) AS fmt_null
FROM ods_user;

-- 手机号格式检查（ods_user.phone）
SELECT
  SUM(CASE WHEN phone RLIKE '^1[3-9][0-9]{9}$' THEN 1 ELSE 0 END) AS phone_normal,
  SUM(CASE WHEN phone RLIKE '^1[3-9][0-9]-[0-9]{4}-[0-9]{4}$' THEN 1 ELSE 0 END) AS phone_dashed,
  SUM(CASE WHEN phone IS NULL OR phone='' THEN 1 ELSE 0 END) AS phone_null
FROM ods_user;

-- ============================================================
-- 5. 准确性：取值是否合理
-- ============================================================

-- ods_user.age 异常值
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN age < 0 THEN 1 ELSE 0 END) AS age_negative,
  SUM(CASE WHEN age > 120 THEN 1 ELSE 0 END) AS age_over_120,
  SUM(CASE WHEN age IS NULL THEN 1 ELSE 0 END) AS age_null,
  MIN(age) AS min_age,
  MAX(age) AS max_age
FROM ods_user;

-- ods_order.pay_amount 异常值
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN pay_amount < 0 THEN 1 ELSE 0 END) AS pay_negative,
  SUM(CASE WHEN pay_amount > 100000 THEN 1 ELSE 0 END) AS pay_over_100k,
  SUM(CASE WHEN pay_amount IS NULL THEN 1 ELSE 0 END) AS pay_null,
  MIN(pay_amount) AS min_pay,
  MAX(pay_amount) AS max_pay
FROM ods_order;

-- ods_product.price 异常值
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN price < 0 THEN 1 ELSE 0 END) AS price_negative,
  SUM(CASE WHEN price > 100000 THEN 1 ELSE 0 END) AS price_over_100k,
  MIN(price) AS min_price,
  MAX(price) AS max_price
FROM ods_product;

-- ods_order_item.quantity 异常值
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN quantity <= 0 THEN 1 ELSE 0 END) AS qty_le_0,
  SUM(CASE WHEN quantity > 99 THEN 1 ELSE 0 END) AS qty_over_99,
  MIN(quantity) AS min_qty,
  MAX(quantity) AS max_qty
FROM ods_order_item;
