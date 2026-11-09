-- ============================================================
-- 第3周 子任务1：DWS 汇总层建表
-- 定位：按主题（天/门店/品类/渠道/用户）轻度汇总，为 ADS 指标层提供数据底座
-- 存储：ORC + ZLIB
-- ============================================================

CREATE DATABASE IF NOT EXISTS ydsh_dws;
USE ydsh_dws;

-- ============================================================
-- 1. dws_sales_day：按天汇总销售（时间序列分析数据源）
-- ============================================================
DROP TABLE IF EXISTS dws_sales_day;
CREATE TABLE dws_sales_day (
  order_date       STRING COMMENT '订单日期 yyyy-MM-dd',
  gmv              DOUBLE COMMENT '成交总额（实付金额之和）',
  order_cnt        BIGINT COMMENT '订单量（去重订单数）',
  user_cnt         BIGINT COMMENT '下单用户数',
  aov              DOUBLE COMMENT '客单价 = gmv / order_cnt'
)
STORED AS ORC TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 2. dws_sales_store_day：按天 × 门店汇总
-- ============================================================
DROP TABLE IF EXISTS dws_sales_store_day;
CREATE TABLE dws_sales_store_day (
  order_date       STRING COMMENT '订单日期',
  store_id         STRING COMMENT '门店ID',
  province         STRING COMMENT '省份',
  city             STRING COMMENT '城市',
  gmv              DOUBLE COMMENT '成交总额',
  order_cnt        BIGINT COMMENT '订单量',
  user_cnt         BIGINT COMMENT '下单用户数'
)
STORED AS ORC TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 3. dws_sales_category_day：按天 × 品类汇总
-- （需走 dwd_order_item_fact JOIN dim_product，因 dwd_order_fact 无 product_id）
-- ============================================================
DROP TABLE IF EXISTS dws_sales_category_day;
CREATE TABLE dws_sales_category_day (
  order_date       STRING COMMENT '订单日期',
  category         STRING COMMENT '商品品类',
  sales_amount     DOUBLE COMMENT '品类销售额',
  order_cnt        BIGINT COMMENT '订单量',
  quantity         BIGINT COMMENT '销售数量'
)
STORED AS ORC TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 4. dws_sales_channel_day：按天 × 渠道汇总
-- ============================================================
DROP TABLE IF EXISTS dws_sales_channel_day;
CREATE TABLE dws_sales_channel_day (
  order_date       STRING COMMENT '订单日期',
  channel          STRING COMMENT '下单渠道',
  gmv              DOUBLE COMMENT '成交总额',
  order_cnt        BIGINT COMMENT '订单量',
  user_cnt         BIGINT COMMENT '下单用户数'
)
STORED AS ORC TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 5. dws_user_value：用户价值汇总（复购率/ARPU 基础）
-- ============================================================
DROP TABLE IF EXISTS dws_user_value;
CREATE TABLE dws_user_value (
  user_id          STRING COMMENT '用户ID',
  total_amount     DOUBLE COMMENT '累计消费金额',
  order_cnt        BIGINT COMMENT '累计订单数',
  first_order_date STRING COMMENT '首单日期',
  last_order_date  STRING COMMENT '最近下单日期',
  avg_amount       DOUBLE COMMENT '单笔平均金额'
)
STORED AS ORC TBLPROPERTIES('orc.compress'='ZLIB');
