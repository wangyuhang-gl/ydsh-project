-- ============================================================
-- 第2周 子任务1：数据清洗（二）—— 枚举字段标准化
-- 目标：将 gender / member_level / order_status / pay_type /
--       channel / behavior_type 统一为规范中文值域；
--       category / brand 去首尾空格、统一大小写。
-- 输入：ydsh_ods 6 张表
-- 输出：ydsh_dwd 5 张表（枚举标准化版，不含异常值/格式处理）
-- ============================================================

USE ydsh_dwd;

-- ============================================================
-- 1. dwd_user：gender / member_level 标准化
-- ============================================================
DROP TABLE IF EXISTS dwd_user;
CREATE TABLE dwd_user AS
SELECT
  user_id,
  user_name,
  -- gender：统一为 男/女/未知
  CASE
    WHEN lower(gender) IN ('男','m','male') THEN '男'
    WHEN lower(gender) IN ('女','f','female') THEN '女'
    ELSE '未知'
  END AS gender,
  age,
  city,
  province,
  register_date,
  -- member_level：统一中文标准值
  CASE
    WHEN lower(member_level) IN ('金卡会员','gold') THEN '金卡会员'
    WHEN lower(member_level) IN ('银卡会员','silver') THEN '银卡会员'
    WHEN lower(member_level) IN ('钻石会员','diamond') THEN '钻石会员'
    WHEN lower(member_level) IN ('普通会员','普通','bronze','normal') THEN '普通会员'
    ELSE '普通会员'
  END AS member_level,
  phone,
  email
FROM ydsh_ods.ods_user;

-- 验证：gender 取值收敛
SELECT 'gender 标准化后' AS item, gender, COUNT(*) AS cnt
FROM dwd_user GROUP BY gender ORDER BY cnt DESC;
-- 验证：member_level 取值收敛
SELECT 'member_level 标准化后' AS item, member_level, COUNT(*) AS cnt
FROM dwd_user GROUP BY member_level ORDER BY cnt DESC;

-- ============================================================
-- 2. dwd_product：category / brand 去空格、统一大小写
-- ============================================================
DROP TABLE IF EXISTS dwd_product;
CREATE TABLE dwd_product AS
SELECT
  product_id,
  product_name,
  trim(category) AS category,           -- 去首尾空格
  sub_category,
  upper(trim(brand)) AS brand,          -- 去空格+全大写统一
  price,
  cost,
  stock,
  status,
  launch_date
FROM ydsh_ods.ods_product;

-- 验证：category 去空格后种类数
SELECT COUNT(DISTINCT category) AS category_cnt FROM dwd_product;
SELECT COUNT(DISTINCT brand) AS brand_cnt FROM dwd_product;

-- ============================================================
-- 3. dwd_order：order_status / pay_type / channel 标准化 + 去重
-- ============================================================
DROP TABLE IF EXISTS dwd_order;
CREATE TABLE dwd_order AS
SELECT order_id, user_id, store_id, order_date, order_time,
       pay_amount, discount_amount, pay_type, order_status, channel
FROM (
  SELECT
    order_id, user_id, store_id, order_date, order_time, pay_amount, discount_amount,
    -- pay_type：统一中文
    CASE
      WHEN lower(pay_type) IN ('微信支付','wechat','微信') THEN '微信支付'
      WHEN lower(pay_type) IN ('支付宝','alipay') THEN '支付宝'
      WHEN pay_type = '货到付款' THEN '货到付款'
      WHEN pay_type = '银行卡' THEN '银行卡'
      ELSE '其他'
    END AS pay_type,
    -- order_status：统一中文
    CASE
      WHEN order_status IN ('已完成','完成','已支付','已付款','3') THEN '已完成'
      WHEN order_status IN ('待支付','1','pending') THEN '待支付'
      WHEN order_status IN ('已取消','已退款','cancelled','2') THEN '已取消'
      WHEN order_status IN ('退款中','refunding','4') THEN '退款中'
      ELSE '其他'
    END AS order_status,
    -- channel：统一
    CASE
      WHEN lower(channel) IN ('app') THEN 'APP'
      WHEN lower(channel) IN ('pc','pc官网') THEN 'PC官网'
      WHEN channel = '小程序' THEN '小程序'
      WHEN channel = '门店' THEN '门店'
      ELSE '其他'
    END AS channel,
    -- 按 order_id 去重，保留最新 order_time
    ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_time DESC) AS rn
  FROM ydsh_ods.ods_order
) t
WHERE rn = 1;

-- 验证：三个枚举字段取值收敛
SELECT 'pay_type' AS f, pay_type AS v, COUNT(*) AS cnt FROM dwd_order GROUP BY pay_type
UNION ALL
SELECT 'order_status', order_status, COUNT(*) FROM dwd_order GROUP BY order_status
UNION ALL
SELECT 'channel', channel, COUNT(*) FROM dwd_order GROUP BY channel
ORDER BY f, cnt DESC;

-- ============================================================
-- 4. dwd_order_item：无枚举字段，直接透传（本周做异常值处理）
-- ============================================================
DROP TABLE IF EXISTS dwd_order_item;
CREATE TABLE dwd_order_item AS
SELECT * FROM ydsh_ods.ods_order_item;

-- ============================================================
-- 5. dwd_user_behavior：behavior_type 标准化
-- ============================================================
DROP TABLE IF EXISTS dwd_user_behavior;
CREATE TABLE dwd_user_behavior AS
SELECT
  behavior_id,
  user_id,
  product_id,
  CASE
    WHEN lower(behavior_type) IN ('浏览','pv','view') THEN '浏览'
    WHEN lower(behavior_type) IN ('加购','cart','add_cart') THEN '加购'
    WHEN lower(behavior_type) IN ('收藏','fav','favorite') THEN '收藏'
    WHEN lower(behavior_type) IN ('购买','buy','purchase') THEN '购买'
    ELSE '其他'
  END AS behavior_type,
  behavior_time,
  session_id
FROM ydsh_ods.ods_user_behavior;

-- 验证：behavior_type 收敛
SELECT behavior_type, COUNT(*) AS cnt
FROM dwd_user_behavior GROUP BY behavior_type ORDER BY cnt DESC;
