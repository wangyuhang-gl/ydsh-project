-- ============================================================
-- 第2周 子任务6：DWD 层维度建模 —— 事实表 DDL
-- 1. dwd_order_fact：订单事实表（按 order_date 分区，ORC）
-- 2. dwd_order_item_fact：订单明细事实表（按 product_id 分桶 8 桶）
-- 注意：分区字段 order_date 不能出现在列定义中
-- ============================================================

USE ydsh_dwd;

-- ============================================================
-- 1. dwd_order_fact：订单事实表（星型模型核心）
--    度量字段：pay_amount, discount_amount（可加度量）
--    外键：user_id, store_id, order_date → 关联 dim_user/dim_store/dim_date
--    分区：按 order_date（yyyy-MM-dd）
-- ============================================================
DROP TABLE IF EXISTS dwd_order_fact;
CREATE TABLE dwd_order_fact (
  order_id         STRING COMMENT '订单编号（业务主键）',
  user_id          STRING COMMENT '用户外键 → dim_user',
  store_id         STRING COMMENT '门店外键 → dim_store',
  order_timestamp  STRING COMMENT '下单时间戳 yyyy-MM-dd HH:mm:ss',
  pay_amount       DOUBLE COMMENT '实付金额（可加度量）',
  discount_amount  DOUBLE COMMENT '优惠金额（可加度量）',
  pay_type         STRING COMMENT '支付方式',
  order_status     STRING COMMENT '订单状态',
  channel          STRING COMMENT '下单渠道'
)
PARTITIONED BY (order_date STRING COMMENT '分区字段：订单日期 yyyy-MM-dd')
STORED AS ORC
TBLPROPERTIES('orc.compress'='ZLIB');

-- ============================================================
-- 2. dwd_order_item_fact：订单明细事实表
--    粒度：一订单×一商品一行
--    度量字段：quantity, item_amount
--    外键：order_id, product_id
--    分桶：按 product_id 分 8 桶（便于与 dim_product 做 map-side join）
-- ============================================================
DROP TABLE IF EXISTS dwd_order_item_fact;
CREATE TABLE dwd_order_item_fact (
  order_id    STRING COMMENT '订单外键',
  product_id  STRING COMMENT '商品外键 → dim_product',
  quantity    INT    COMMENT '购买数量（可加度量）',
  unit_price  DOUBLE COMMENT '商品单价',
  discount    DOUBLE COMMENT '折扣率',
  item_amount DOUBLE COMMENT '明细金额 = 单价×数量×折扣（可加度量）'
)
CLUSTERED BY (product_id) INTO 8 BUCKETS
STORED AS ORC
TBLPROPERTIES('orc.compress'='ZLIB');

-- 验证
SHOW TABLES IN ydsh_dwd LIKE 'dwd_*_fact';
