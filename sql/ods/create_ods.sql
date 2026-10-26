-- ============================================================
-- ODS 贴源层建表脚本
-- 数据库：ydsh_ods
-- 说明：6 张业务表建表，逗号分隔，跳过表头
-- ============================================================

-- 创建数据库
CREATE DATABASE IF NOT EXISTS ydsh_ods;
USE ydsh_ods;

-- -----------------------------------------------------------
-- 1. ods_user 用户信息表
-- -----------------------------------------------------------
DROP TABLE IF EXISTS ods_user;
CREATE TABLE IF NOT EXISTS ods_user (
  user_id       STRING COMMENT '用户编号（主键）',
  user_name     STRING COMMENT '用户姓名',
  gender        STRING COMMENT '性别（含异常值）',
  age           INT    COMMENT '年龄（含缺失、异常）',
  city          STRING COMMENT '城市',
  province      STRING COMMENT '省份',
  register_date STRING COMMENT '注册日期（格式不一致）',
  member_level  STRING COMMENT '会员等级（中英文混用）',
  phone         STRING COMMENT '手机号（格式不一致）',
  email         STRING COMMENT '邮箱（部分缺失）'
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
TBLPROPERTIES('skip.header.line.count'='1');

-- -----------------------------------------------------------
-- 2. ods_product 商品信息表
-- -----------------------------------------------------------
DROP TABLE IF EXISTS ods_product;
CREATE TABLE IF NOT EXISTS ods_product (
  product_id   STRING COMMENT '商品编号（主键）',
  product_name STRING COMMENT '商品名称',
  category     STRING COMMENT '一级类目（大小写/空格异常）',
  sub_category STRING COMMENT '二级类目',
  brand        STRING COMMENT '品牌（大小写异常）',
  price        DOUBLE COMMENT '售价（含负数、异常高价）',
  cost         DOUBLE COMMENT '成本价',
  stock        INT    COMMENT '库存数量',
  status       STRING COMMENT '状态',
  launch_date  STRING COMMENT '上架日期（部分缺失）'
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
TBLPROPERTIES('skip.header.line.count'='1');

-- -----------------------------------------------------------
-- 3. ods_store 门店信息表
-- -----------------------------------------------------------
DROP TABLE IF EXISTS ods_store;
CREATE TABLE IF NOT EXISTS ods_store (
  store_id   STRING COMMENT '门店编号（主键）',
  store_name STRING COMMENT '门店名称',
  province   STRING COMMENT '省份',
  city       STRING COMMENT '城市',
  district   STRING COMMENT '区县',
  address    STRING COMMENT '详细地址',
  open_date  STRING COMMENT '开业日期',
  area       INT    COMMENT '营业面积（㎡）',
  manager    STRING COMMENT '店长姓名'
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
TBLPROPERTIES('skip.header.line.count'='1');

-- -----------------------------------------------------------
-- 4. ods_order 订单主表
-- -----------------------------------------------------------
DROP TABLE IF EXISTS ods_order;
CREATE TABLE IF NOT EXISTS ods_order (
  order_id        STRING COMMENT '订单编号（应唯一，含重复）',
  user_id         STRING COMMENT '用户编号',
  store_id        STRING COMMENT '门店编号',
  order_date      STRING COMMENT '下单日期（格式不一致）',
  order_time      STRING COMMENT '下单时间',
  pay_amount      DOUBLE COMMENT '实付金额（含负数、异常）',
  discount_amount DOUBLE COMMENT '优惠金额',
  pay_type        STRING COMMENT '支付方式（中英文混用）',
  order_status    STRING COMMENT '订单状态（取值不规范）',
  channel         STRING COMMENT '下单渠道（大小写混用）'
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
TBLPROPERTIES('skip.header.line.count'='1');

-- -----------------------------------------------------------
-- 5. ods_order_item 订单明细表
-- -----------------------------------------------------------
DROP TABLE IF EXISTS ods_order_item;
CREATE TABLE IF NOT EXISTS ods_order_item (
  item_id    STRING COMMENT '明细编号（主键）',
  order_id   STRING COMMENT '所属订单编号',
  product_id STRING COMMENT '商品编号',
  quantity   INT    COMMENT '购买数量（含 0、负数、超大值）',
  unit_price DOUBLE COMMENT '商品单价',
  discount   DOUBLE COMMENT '折扣率（0～1）'
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
TBLPROPERTIES('skip.header.line.count'='1');

-- -----------------------------------------------------------
-- 6. ods_user_behavior 用户行为日志表
-- -----------------------------------------------------------
DROP TABLE IF EXISTS ods_user_behavior;
CREATE TABLE IF NOT EXISTS ods_user_behavior (
  behavior_id   STRING COMMENT '行为编号（主键）',
  user_id       STRING COMMENT '用户编号',
  product_id    STRING COMMENT '商品编号',
  behavior_type STRING COMMENT '行为类型（中英文混用）',
  behavior_time STRING COMMENT '行为发生时间（格式不一致）',
  session_id    STRING COMMENT '会话编号'
)
ROW FORMAT DELIMITED FIELDS TERMINATED BY ','
STORED AS TEXTFILE
TBLPROPERTIES('skip.header.line.count'='1');

-- ============================================================
-- 验证：查看所有表
-- ============================================================
SHOW TABLES IN ydsh_ods;
