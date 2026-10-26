-- ============================================================
-- ODS 层数据导入脚本
-- 说明：将 6 张 CSV 加载到 ODS 层（数据文件挂载在容器 /data 目录）
-- ============================================================

USE ydsh_ods;

-- 1. ods_user
LOAD DATA LOCAL INPATH '/data/ods_user.csv' OVERWRITE INTO TABLE ods_user;

-- 2. ods_product
LOAD DATA LOCAL INPATH '/data/ods_product.csv' OVERWRITE INTO TABLE ods_product;

-- 3. ods_store
LOAD DATA LOCAL INPATH '/data/ods_store.csv' OVERWRITE INTO TABLE ods_store;

-- 4. ods_order
LOAD DATA LOCAL INPATH '/data/ods_order.csv' OVERWRITE INTO TABLE ods_order;

-- 5. ods_order_item
LOAD DATA LOCAL INPATH '/data/ods_order_item.csv' OVERWRITE INTO TABLE ods_order_item;

-- 6. ods_user_behavior
LOAD DATA LOCAL INPATH '/data/ods_user_behavior.csv' OVERWRITE INTO TABLE ods_user_behavior;

-- ============================================================
-- 行数校验
-- ============================================================
SELECT 'ods_user' AS table_name, COUNT(*) AS cnt FROM ods_user
UNION ALL
SELECT 'ods_product', COUNT(*) FROM ods_product
UNION ALL
SELECT 'ods_store', COUNT(*) FROM ods_store
UNION ALL
SELECT 'ods_order', COUNT(*) FROM ods_order
UNION ALL
SELECT 'ods_order_item', COUNT(*) FROM ods_order_item
UNION ALL
SELECT 'ods_user_behavior', COUNT(*) FROM ods_user_behavior;
