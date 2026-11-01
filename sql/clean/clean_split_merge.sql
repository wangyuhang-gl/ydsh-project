-- ============================================================
-- 第2周 子任务3：数据清洗（二）—— 字段拆分合并与编码映射
-- 目标：① order_date + order_time 合并为 order_timestamp；
--       ② city + province 合并为 region；
--       ③ 建立编码映射表 dim_code_map，DWD 层通过 JOIN 完成编码转换。
-- 输入：ydsh_dwd 已做枚举+异常+格式的表（子任务2产出）
-- 输出：ydsh_dwd 最终版 dwd_order（含 order_timestamp）、dwd_user（含 region）、
--       ydsh_dwd.dim_code_map 编码映射表
-- ============================================================

USE ydsh_dwd;

-- ============================================================
-- 1. 建立编码映射表 dim_code_map
--    统一管理会员等级、支付方式、订单状态、渠道等枚举的编码
-- ============================================================
DROP TABLE IF EXISTS dim_code_map;
CREATE TABLE dim_code_map (
  code_type  STRING COMMENT '编码类型',
  code_value STRING COMMENT '编码值',
  code_name  STRING COMMENT '编码中文名称',
  sort_no    INT    COMMENT '排序号'
)
STORED AS ORC
TBLPROPERTIES('orc.compress'='ZLIB');

-- 插入编码映射数据
INSERT OVERWRITE TABLE dim_code_map
SELECT 'member_level', 'N',  '普通会员', 1 UNION ALL
SELECT 'member_level', 'S',  '银卡会员', 2 UNION ALL
SELECT 'member_level', 'G',  '金卡会员', 3 UNION ALL
SELECT 'member_level', 'D',  '钻石会员', 4
UNION ALL
SELECT 'pay_type', 'WXPAY',  '微信支付', 1 UNION ALL
SELECT 'pay_type', 'ALIPAY', '支付宝',   2 UNION ALL
SELECT 'pay_type', 'COD',    '货到付款', 3 UNION ALL
SELECT 'pay_type', 'BANK',   '银行卡',   4
UNION ALL
SELECT 'order_status', 'COMPLETED', '已完成', 1 UNION ALL
SELECT 'order_status', 'PENDING',   '待支付', 2 UNION ALL
SELECT 'order_status', 'CANCELLED', '已取消', 3 UNION ALL
SELECT 'order_status', 'REFUNDING', '退款中', 4
UNION ALL
SELECT 'channel', 'APP',     'APP',     1 UNION ALL
SELECT 'channel', 'PC',      'PC官网',  2 UNION ALL
SELECT 'channel', 'MINI',    '小程序',  3 UNION ALL
SELECT 'channel', 'STORE',   '门店',    4;

-- 验证
SELECT code_type, COUNT(*) AS cnt FROM dim_code_map GROUP BY code_type;

-- ============================================================
-- 2. dwd_user：合并 city + province 为 region，并关联编码表
-- ============================================================
DROP TABLE IF EXISTS dwd_user_tmp;
CREATE TABLE dwd_user_tmp AS SELECT * FROM ydsh_dwd.dwd_user;
DROP TABLE IF EXISTS dwd_user;
CREATE TABLE dwd_user AS
SELECT
  u.user_id,
  u.user_name,
  u.gender,
  u.age,
  u.city,
  u.province,
  -- 合并省份+城市为 region
  concat(u.province, '-', u.city) AS region,
  u.register_date,
  -- 关联编码表：member_level 中文 → 编码（演示编码映射）
  COALESCE(m.code_value, 'N') AS member_level_code,
  u.member_level,
  u.phone,
  u.email
FROM ydsh_dwd.dwd_user_tmp u
LEFT JOIN ydsh_dwd.dim_code_map m
  ON m.code_type = 'member_level' AND m.code_name = u.member_level;
DROP TABLE IF EXISTS dwd_user_tmp;

-- 验证 region 非空
SELECT COUNT(*) AS total, SUM(CASE WHEN region IS NULL THEN 1 ELSE 0 END) AS region_null
FROM dwd_user;

-- ============================================================
-- 3. dwd_order：合并 order_date + order_time 为 order_timestamp
--    （注意：order_date 已是 yyyy-MM-dd，order_time 可能是 HH:mm:ss）
-- ============================================================
DROP TABLE IF EXISTS dwd_order_tmp;
CREATE TABLE dwd_order_tmp AS SELECT * FROM ydsh_dwd.dwd_order;
DROP TABLE IF EXISTS dwd_order;
CREATE TABLE dwd_order AS
SELECT
  order_id,
  user_id,
  store_id,
  order_date,
  order_time,
  -- 合并为完整时间戳
  concat(order_date, ' ', order_time) AS order_timestamp,
  pay_amount,
  discount_amount,
  pay_type,
  order_status,
  channel
FROM ydsh_dwd.dwd_order_tmp;
DROP TABLE IF EXISTS dwd_order_tmp;

-- 验证 order_timestamp 格式
SELECT COUNT(*) AS total,
       SUM(CASE WHEN order_timestamp NOT RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$' THEN 1 ELSE 0 END) AS bad_ts
FROM dwd_order;

-- ============================================================
-- 4. dwd_order_item：计算 item_amount（明细金额 = 单价 × 数量 × 折扣）
--    为后续品类销售分析做准备
-- ============================================================
DROP TABLE IF EXISTS dwd_order_item_tmp;
CREATE TABLE dwd_order_item_tmp AS SELECT * FROM ydsh_dwd.dwd_order_item;
DROP TABLE IF EXISTS dwd_order_item;
CREATE TABLE dwd_order_item AS
SELECT
  item_id,
  order_id,
  product_id,
  quantity,
  unit_price,
  discount,
  ROUND(unit_price * quantity * COALESCE(discount, 1), 2) AS item_amount
FROM ydsh_dwd.dwd_order_item_tmp;
DROP TABLE IF EXISTS dwd_order_item_tmp;

-- 验证
SELECT COUNT(*) AS total, SUM(item_amount) AS total_item_amount FROM dwd_order_item;

-- ============================================================
-- 5. dwd_user_behavior：无需拆分合并，透传（格式已在子任务2统一）
-- ============================================================
-- dwd_user_behavior 已在子任务2完成，无需额外处理
SELECT behavior_type, COUNT(*) AS cnt FROM dwd_user_behavior GROUP BY behavior_type;
