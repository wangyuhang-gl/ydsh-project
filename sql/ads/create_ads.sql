-- ============================================================
-- 第3周 子任务1：ADS 应用层建表
-- 定位：面向具体业务场景的输出表，直接供报表/可视化/AI 洞察使用
-- 存储：ORC + ZLIB
-- ============================================================

CREATE DATABASE IF NOT EXISTS ydsh_ads;
USE ydsh_ads;

-- ============================================================
-- 1. ads_kpi_overview：核心 KPI 总览（单行结果表）
-- ============================================================
DROP TABLE IF EXISTS ads_kpi_overview;
CREATE TABLE ads_kpi_overview (
  gmv              DOUBLE COMMENT '成交总额',
  order_cnt        BIGINT COMMENT '订单量',
  aov              DOUBLE COMMENT '客单价',
  active_users     BIGINT COMMENT '活跃用户数（有下单）',
  repurchase_rate  DOUBLE COMMENT '复购率（下单≥2次用户数 / 下单用户数）',
  category_cnt     BIGINT COMMENT '品类数'
)
STORED AS ORC TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 2. ads_category_sales：品类销售排名（全量，供 TopN 查询）
-- ============================================================
DROP TABLE IF EXISTS ads_category_sales;
CREATE TABLE ads_category_sales (
  category         STRING COMMENT '品类',
  sales_amount     DOUBLE COMMENT '销售额',
  order_cnt        BIGINT COMMENT '订单量',
  quantity         BIGINT COMMENT '销量',
  avg_item_price   DOUBLE COMMENT '客单品类值 = 销售额/订单量'
)
STORED AS ORC TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 3. ads_channel_sales：渠道销售分析
-- ============================================================
DROP TABLE IF EXISTS ads_channel_sales;
CREATE TABLE ads_channel_sales (
  channel          STRING COMMENT '渠道',
  gmv              DOUBLE COMMENT '销售额',
  order_cnt        BIGINT COMMENT '订单量',
  aov              DOUBLE COMMENT '客单价',
  gmv_ratio        DOUBLE COMMENT 'GMV 占比'
)
STORED AS ORC TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 4. ads_user_value_segment：用户价值分层（RFM 简化版）
-- 分层规则：按累计消费金额分 4 档
-- ============================================================
DROP TABLE IF EXISTS ads_user_value_segment;
CREATE TABLE ads_user_value_segment (
  segment          STRING COMMENT '价值分层',
  user_cnt         BIGINT COMMENT '用户数',
  total_amount     DOUBLE COMMENT '该层总消费',
  avg_amount       DOUBLE COMMENT '该层人均消费',
  user_ratio       DOUBLE COMMENT '用户占比',
  amount_ratio     DOUBLE COMMENT '消费占比'
)
STORED AS ORC TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 5. ads_daily_sales：销售日报（供时间序列分析与预测建模）
-- ============================================================
DROP TABLE IF EXISTS ads_daily_sales;
CREATE TABLE ads_daily_sales (
  order_date       STRING COMMENT '日期',
  gmv              DOUBLE COMMENT '当日 GMV',
  order_cnt        BIGINT COMMENT '当日订单量',
  user_cnt         BIGINT COMMENT '当日下单用户数',
  aov              DOUBLE COMMENT '当日客单价',
  weekday          STRING COMMENT '星期几'
)
STORED AS ORC TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 6. ads_store_ranking：门店销售排名 TOP
-- ============================================================
DROP TABLE IF EXISTS ads_store_ranking;
CREATE TABLE ads_store_ranking (
  store_id         STRING COMMENT '门店ID',
  province         STRING COMMENT '省份',
  city             STRING COMMENT '城市',
  gmv              DOUBLE COMMENT '销售额',
  order_cnt        BIGINT COMMENT '订单量'
)
STORED AS ORC TBLPROPERTIES('orc.compress'='ZLIB');
