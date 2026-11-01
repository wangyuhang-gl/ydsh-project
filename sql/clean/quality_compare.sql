SET tez.counters.max=5000;

-- 1. age 缺失
SELECT 'age缺失' AS metric, COUNT(*) AS before_cnt, 0 AS after_cnt FROM ydsh_ods.ods_user WHERE age IS NULL;
SELECT 'age缺失' AS metric, 0 AS before_cnt, COUNT(*) AS after_cnt FROM ydsh_dwd.dwd_user WHERE age IS NULL;

-- 2. gender 不规范
SELECT 'gender不规范' AS metric, COUNT(*) AS before_cnt, 0 AS after_cnt FROM ydsh_ods.ods_user WHERE gender NOT IN ('男','女') OR gender IS NULL;
SELECT 'gender不规范' AS metric, 0 AS before_cnt, COUNT(*) AS after_cnt FROM ydsh_dwd.dwd_user WHERE gender NOT IN ('男','女','未知');

-- 3. register_date 格式异常
SELECT 'register_date格式异常' AS metric, COUNT(*) AS before_cnt, 0 AS after_cnt FROM ydsh_ods.ods_user WHERE register_date NOT RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$';
SELECT 'register_date格式异常' AS metric, 0 AS before_cnt, COUNT(*) AS after_cnt FROM ydsh_dwd.dwd_user WHERE register_date NOT RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$';

-- 4. order_id 重复
SELECT 'order_id重复' AS metric, COUNT(*)-COUNT(DISTINCT order_id) AS before_cnt, 0 AS after_cnt FROM ydsh_ods.ods_order;
SELECT 'order_id重复' AS metric, 0 AS before_cnt, COUNT(*)-COUNT(DISTINCT order_id) AS after_cnt FROM ydsh_dwd.dwd_order;

-- 5. pay_amount 负值
SELECT 'pay_amount负值' AS metric, COUNT(*) AS before_cnt, 0 AS after_cnt FROM ydsh_ods.ods_order WHERE pay_amount < 0;
SELECT 'pay_amount负值' AS metric, 0 AS before_cnt, COUNT(*) AS after_cnt FROM ydsh_dwd.dwd_order WHERE pay_amount < 0;

-- 6. quantity 异常
SELECT 'quantity异常' AS metric, COUNT(*) AS before_cnt, 0 AS after_cnt FROM ydsh_ods.ods_order_item WHERE quantity <= 0 OR quantity > 99;
SELECT 'quantity异常' AS metric, 0 AS before_cnt, COUNT(*) AS after_cnt FROM ydsh_dwd.dwd_order_item WHERE quantity <= 0 OR quantity > 99;

-- 7. behavior_type 不规范
SELECT 'behavior_type不规范' AS metric, COUNT(*) AS before_cnt, 0 AS after_cnt FROM ydsh_ods.ods_user_behavior WHERE lower(behavior_type) NOT IN ('浏览','pv','view','加购','cart','add_cart','收藏','fav','favorite','购买','buy','purchase');
SELECT 'behavior_type不规范' AS metric, 0 AS before_cnt, COUNT(*) AS after_cnt FROM ydsh_dwd.dwd_user_behavior WHERE behavior_type NOT IN ('浏览','加购','收藏','购买');
