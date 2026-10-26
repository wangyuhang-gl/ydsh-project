-- ============================================================
-- 数据清洗（一）：缺失值处理
-- 目标表：dwd_user、dwd_product
-- ============================================================

-- 创建 DWD 层数据库
CREATE DATABASE IF NOT EXISTS ydsh_dwd;
USE ydsh_dwd;

-- ============================================================
-- 1. ods_user 缺失值处理 → dwd_user
--    - age：用有效年龄的均值填充（排除 NULL、负值、>120）
--    - email：保留空值并标记为 'unknown'
--    - gender：空值标记为 '未知'
--    - member_level：空值标记为 '普通会员'
-- ============================================================

-- 1.1 计算有效年龄均值（在 ydsh_ods 库执行）
-- SELECT AVG(age) FROM ydsh_ods.ods_user
-- WHERE age IS NOT NULL AND age BETWEEN 1 AND 120;

-- 1.2 创建清洗后的用户表
DROP TABLE IF EXISTS dwd_user;
CREATE TABLE dwd_user AS
SELECT
  user_id,
  user_name,
  -- gender：空值/异常值统一为 '未知'
  CASE
    WHEN gender IS NULL OR gender = '' THEN '未知'
    WHEN gender IN ('男', 'M', 'm') THEN '男'
    WHEN gender IN ('女', 'F', 'f') THEN '女'
    ELSE '未知'
  END AS gender,
  -- age：用均值填充空值和异常值（均值需替换为实际计算值）
  CASE
    WHEN age IS NULL OR age < 0 OR age > 120 THEN 35  -- 35 为示例均值，需替换
    ELSE age
  END AS age,
  city,
  province,
  -- register_date：统一为 yyyy-MM-dd 格式
  CASE
    WHEN register_date RLIKE '^[0-9]{4}/[0-9]{2}/[0-9]{2}$'
      THEN regexp_replace(register_date, '/', '-')
    WHEN register_date RLIKE '^[0-9]{8}$'
      THEN concat(substr(register_date,1,4),'-',substr(register_date,5,2),'-',substr(register_date,7,2))
    ELSE register_date
  END AS register_date,
  -- member_level：统一中文，空值标记为 '普通会员'
  CASE
    WHEN member_level IS NULL OR member_level = '' THEN '普通会员'
    WHEN lower(member_level) = 'gold' OR member_level = '金卡会员' THEN '金卡会员'
    WHEN lower(member_level) = 'silver' OR member_level = '银卡会员' THEN '银卡会员'
    WHEN lower(member_level) = 'bronze' OR member_level = '普通' THEN '普通会员'
    ELSE member_level
  END AS member_level,
  -- phone：去掉横杠，统一为 11 位数字
  regexp_replace(phone, '-', '') AS phone,
  -- email：空值标记为 'unknown'
  CASE WHEN email IS NULL OR email = '' THEN 'unknown' ELSE email END AS email
FROM ydsh_ods.ods_user;

-- 验证：age 无空值、无负值、无超 120
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN age IS NULL THEN 1 ELSE 0 END) AS age_null,
  SUM(CASE WHEN age < 0 THEN 1 ELSE 0 END) AS age_negative,
  SUM(CASE WHEN age > 120 THEN 1 ELSE 0 END) AS age_over_120
FROM dwd_user;

-- ============================================================
-- 2. ods_product 缺失值处理 → dwd_product
--    - launch_date：空值用 '2024-01-01' 补全（或按规则补全）
-- ============================================================

DROP TABLE IF EXISTS dwd_product;
CREATE TABLE dwd_product AS
SELECT
  product_id,
  product_name,
  -- category：去除首尾空格
  trim(category) AS category,
  sub_category,
  brand,
  -- price：负价格取绝对值
  CASE WHEN price < 0 THEN abs(price) ELSE price END AS price,
  cost,
  stock,
  status,
  -- launch_date：空值补全
  CASE WHEN launch_date IS NULL OR launch_date = '' THEN '2024-01-01' ELSE launch_date END AS launch_date
FROM ydsh_ods.ods_product;

-- 验证：launch_date 无空值
SELECT
  COUNT(*) AS total,
  SUM(CASE WHEN launch_date IS NULL OR launch_date = '' THEN 1 ELSE 0 END) AS launch_date_null
FROM dwd_product;

-- ============================================================
-- 3. ods_store 无需缺失值处理（数据较干净），直接写入 dwd
-- ============================================================

DROP TABLE IF EXISTS dwd_store;
CREATE TABLE dwd_store AS
SELECT * FROM ydsh_ods.ods_store;
