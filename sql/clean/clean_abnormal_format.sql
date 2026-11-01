-- ============================================================
-- 第2周 子任务2：数据清洗（二）—— 异常值与格式标准化
-- 目标：处理负金额/超大金额/负年龄/超大年龄/数量异常；
--       统一日期格式为 yyyy-MM-dd；手机号去分隔符；
--       行为时间统一为 yyyy-MM-dd HH:mm:ss。
-- 输入：ydsh_dwd 已做枚举标准化的表（子任务1产出）
-- 输出：ydsh_dwd 异常值+格式标准化后的表（覆盖子任务1）
-- ============================================================

USE ydsh_dwd;

-- ============================================================
-- 1. 异常值阈值预计算（分位数）
-- ============================================================
-- 注意：Hive 中 DOUBLE 类型必须用 percentile_approx，不能用 percentile
SELECT 'pay_amount P99' AS metric, percentile_approx(pay_amount, 0.99, 1000) AS val
FROM ydsh_ods.ods_order
UNION ALL
SELECT 'pay_amount 最小值', MIN(pay_amount) FROM ydsh_ods.ods_order
UNION ALL
SELECT 'age 最大值', MAX(age) FROM ydsh_ods.ods_user
UNION ALL
SELECT 'quantity 最大值', MAX(quantity) FROM ydsh_ods.ods_order_item;

-- ============================================================
-- 2. dwd_user：age 异常 + register_date 格式 + phone 格式 + email
-- ============================================================
DROP TABLE IF EXISTS dwd_user_tmp;
CREATE TABLE dwd_user_tmp AS SELECT * FROM ydsh_dwd.dwd_user;
DROP TABLE IF EXISTS dwd_user;
CREATE TABLE dwd_user AS
SELECT
  user_id,
  user_name,
  gender,
  -- age：NULL/负值/>120 用有效均值 41 填充
  CASE WHEN age IS NULL OR age < 0 OR age > 120 THEN 41 ELSE age END AS age,
  city,
  province,
  -- register_date：三种格式统一为 yyyy-MM-dd
  CASE
    WHEN register_date RLIKE '^[0-9]{4}/[0-9]{2}/[0-9]{2}$'
      THEN regexp_replace(register_date, '/', '-')
    WHEN register_date RLIKE '^[0-9]{8}$'
      THEN concat(substr(register_date,1,4),'-',substr(register_date,5,2),'-',substr(register_date,7,2))
    ELSE register_date
  END AS register_date,
  member_level,
  -- phone：去横杠，统一为纯数字
  regexp_replace(phone, '-', '') AS phone,
  -- email：空值标记 unknown
  CASE WHEN email IS NULL OR email = '' THEN 'unknown' ELSE email END AS email
FROM ydsh_dwd.dwd_user_tmp;
DROP TABLE IF EXISTS dwd_user_tmp;

-- 验证：age 无空值/负值/超120
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN age IS NULL THEN 1 ELSE 0 END) AS age_null,
  SUM(CASE WHEN age < 0 THEN 1 ELSE 0 END) AS age_negative,
  SUM(CASE WHEN age > 120 THEN 1 ELSE 0 END) AS age_over_120
FROM dwd_user;
-- 验证：register_date 全部 yyyy-MM-dd
SELECT COUNT(*) AS non_std_date FROM dwd_user
WHERE register_date NOT RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$';

-- ============================================================
-- 3. dwd_product：price 异常 + launch_date 格式
-- ============================================================
DROP TABLE IF EXISTS dwd_product_tmp;
CREATE TABLE dwd_product_tmp AS SELECT * FROM ydsh_dwd.dwd_product;
DROP TABLE IF EXISTS dwd_product;
CREATE TABLE dwd_product AS
SELECT
  product_id,
  product_name,
  category,
  sub_category,
  brand,
  -- price：负值取绝对值；>10000 的异常高价保留原值（高端商品，不截断）
  CASE WHEN price < 0 THEN abs(price) ELSE price END AS price,
  cost,
  stock,
  status,
  -- launch_date：空值补 '2024-01-01'，非标准格式尝试转换
  CASE
    WHEN launch_date IS NULL OR launch_date = '' THEN '2024-01-01'
    WHEN launch_date RLIKE '^[0-9]{4}/[0-9]{2}/[0-9]{2}$' THEN regexp_replace(launch_date, '/', '-')
    WHEN launch_date RLIKE '^[0-9]{8}$' THEN concat(substr(launch_date,1,4),'-',substr(launch_date,5,2),'-',substr(launch_date,7,2))
    ELSE launch_date
  END AS launch_date
FROM ydsh_dwd.dwd_product_tmp;
DROP TABLE IF EXISTS dwd_product_tmp;

-- 验证
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN price <= 0 THEN 1 ELSE 0 END) AS price_le_zero,
  SUM(CASE WHEN launch_date IS NULL OR launch_date = '' THEN 1 ELSE 0 END) AS launch_date_null
FROM dwd_product;

-- ============================================================
-- 4. dwd_order：pay_amount 异常 + order_date 格式
-- ============================================================
DROP TABLE IF EXISTS dwd_order_tmp;
CREATE TABLE dwd_order_tmp AS SELECT * FROM ydsh_dwd.dwd_order;
DROP TABLE IF EXISTS dwd_order;
CREATE TABLE dwd_order AS
SELECT
  order_id,
  user_id,
  store_id,
  -- order_date：统一格式
  CASE
    WHEN order_date RLIKE '^[0-9]{4}/[0-9]{2}/[0-9]{2}$' THEN regexp_replace(order_date, '/', '-')
    WHEN order_date RLIKE '^[0-9]{8}$' THEN concat(substr(order_date,1,4),'-',substr(order_date,5,2),'-',substr(order_date,7,2))
    ELSE order_date
  END AS order_date,
  order_time,
  -- pay_amount：负值取绝对值（脏数据修正）；超大值保留（高端订单不截断）
  CASE WHEN pay_amount < 0 THEN abs(pay_amount) ELSE pay_amount END AS pay_amount,
  -- discount_amount：越界修正（<0 取 abs，>pay_amount 置为 pay_amount）
  CASE
    WHEN discount_amount < 0 THEN abs(discount_amount)
    WHEN discount_amount > pay_amount THEN pay_amount
    ELSE discount_amount
  END AS discount_amount,
  pay_type,
  order_status,
  channel
FROM ydsh_dwd.dwd_order_tmp;
DROP TABLE IF EXISTS dwd_order_tmp;

-- 验证
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN pay_amount < 0 THEN 1 ELSE 0 END) AS pay_negative,
  SUM(CASE WHEN discount_amount > pay_amount THEN 1 ELSE 0 END) AS discount_over
FROM dwd_order;

-- ============================================================
-- 5. dwd_order_item：quantity 异常 + unit_price 异常
-- ============================================================
DROP TABLE IF EXISTS dwd_order_item_tmp;
CREATE TABLE dwd_order_item_tmp AS SELECT * FROM ydsh_dwd.dwd_order_item;
DROP TABLE IF EXISTS dwd_order_item;
CREATE TABLE dwd_order_item AS
SELECT
  item_id,
  order_id,
  product_id,
  -- quantity：<=0 或 >99 置为 1（合理单量上限）
  CASE WHEN quantity <= 0 OR quantity > 99 THEN 1 ELSE quantity END AS quantity,
  -- unit_price：负值取 abs
  CASE WHEN unit_price < 0 THEN abs(unit_price) ELSE unit_price END AS unit_price,
  discount
FROM ydsh_dwd.dwd_order_item_tmp;
DROP TABLE IF EXISTS dwd_order_item_tmp;

-- 验证
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN quantity <= 0 OR quantity > 99 THEN 1 ELSE 0 END) AS qty_abnormal,
  SUM(CASE WHEN unit_price <= 0 THEN 1 ELSE 0 END) AS price_le_zero
FROM dwd_order_item;

-- ============================================================
-- 6. dwd_user_behavior：behavior_time 格式统一
-- ============================================================
DROP TABLE IF EXISTS dwd_user_behavior_tmp;
CREATE TABLE dwd_user_behavior_tmp AS SELECT * FROM ydsh_dwd.dwd_user_behavior;
DROP TABLE IF EXISTS dwd_user_behavior;
CREATE TABLE dwd_user_behavior AS
SELECT
  behavior_id,
  user_id,
  product_id,
  behavior_type,
  -- behavior_time：统一为 yyyy-MM-dd HH:mm:ss
  CASE
    WHEN behavior_time RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$' THEN behavior_time
    WHEN behavior_time RLIKE '^[0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$'
      THEN regexp_replace(behavior_time, '/', '-')
    WHEN behavior_time RLIKE '^[0-9]{8}[0-9]{6}$'
      THEN concat(substr(behavior_time,1,4),'-',substr(behavior_time,5,2),'-',substr(behavior_time,7,2),
                  ' ',substr(behavior_time,9,2),':',substr(behavior_time,11,2),':',substr(behavior_time,13,2))
    ELSE behavior_time
  END AS behavior_time,
  session_id
FROM ydsh_dwd.dwd_user_behavior_tmp;
DROP TABLE IF EXISTS dwd_user_behavior_tmp;

-- 验证
SELECT COUNT(*) AS non_std_time FROM dwd_user_behavior
WHERE behavior_time NOT RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$';
