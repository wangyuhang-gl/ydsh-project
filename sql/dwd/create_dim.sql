-- ============================================================
-- 第2周 子任务6：DWD 层维度建模 —— 维度表 DDL
-- 星型模型：4 张维度表（用户/商品/门店/时间）+ 订单事实表
-- 存储格式：ORC（列式压缩）
-- ============================================================

USE ydsh_dwd;

-- ============================================================
-- 1. dim_user：用户维度表
-- ============================================================
DROP TABLE IF EXISTS dim_user;
CREATE TABLE dim_user (
  user_id        STRING COMMENT '用户编号（主键）',
  user_name      STRING COMMENT '用户姓名',
  gender         STRING COMMENT '性别（标准值：男/女/未知）',
  age            INT    COMMENT '年龄',
  city           STRING COMMENT '城市',
  province       STRING COMMENT '省份',
  region         STRING COMMENT '省-市（合并字段）',
  member_level   STRING COMMENT '会员等级（标准中文）',
  register_date  STRING COMMENT '注册日期 yyyy-MM-dd'
)
STORED AS ORC
TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 2. dim_product：商品维度表
-- ============================================================
DROP TABLE IF EXISTS dim_product;
CREATE TABLE dim_product (
  product_id    STRING COMMENT '商品编号（主键）',
  product_name  STRING COMMENT '商品名称',
  category      STRING COMMENT '一级类目',
  sub_category  STRING COMMENT '二级类目',
  brand         STRING COMMENT '品牌',
  price         DOUBLE COMMENT '参考售价',
  cost          DOUBLE COMMENT '成本价',
  status        STRING COMMENT '商品状态',
  launch_date   STRING COMMENT '上架日期'
)
STORED AS ORC
TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 3. dim_store：门店维度表
-- ============================================================
DROP TABLE IF EXISTS dim_store;
CREATE TABLE dim_store (
  store_id    STRING COMMENT '门店编号（主键）',
  store_name  STRING COMMENT '门店名称',
  province    STRING COMMENT '省份',
  city        STRING COMMENT '城市',
  district    STRING COMMENT '区县',
  address     STRING COMMENT '详细地址',
  open_date   STRING COMMENT '开业日期',
  area        INT    COMMENT '营业面积（㎡）',
  manager     STRING COMMENT '店长姓名'
)
STORED AS ORC
TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 4. dim_date：时间维度表（从订单日期生成）
-- ============================================================
DROP TABLE IF EXISTS dim_date;
CREATE TABLE dim_date (
  date_id        STRING COMMENT '日期ID（yyyy-MM-dd，主键）',
  year           INT    COMMENT '年',
  quarter        INT    COMMENT '季度（1~4）',
  month          INT    COMMENT '月（1~12）',
  day            INT    COMMENT '日（1~31）',
  week_of_year   INT    COMMENT '年内第几周',
  day_of_week    INT    COMMENT '周几（1=周一）',
  is_weekend     STRING COMMENT '是否周末（是/否）'
)
STORED AS ORC
TBLPROPERTIES('orc.compress'='ZLIB');

-- 验证
SHOW TABLES IN ydsh_dwd LIKE 'dim_*';
