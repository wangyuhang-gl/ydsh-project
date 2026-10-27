-- 五维度扫描（拆小查询，避免 Tez counters 超限）
SET tez.counters.max=2000;
USE ydsh_ods;

-- ods_user 完整性
SELECT 'ods_user|完整性|user_name空值' AS item, COUNT(*) AS v FROM ods_user WHERE user_name IS NULL OR trim(user_name)=''
UNION ALL SELECT 'ods_user|完整性|age空值', COUNT(*) FROM ods_user WHERE age IS NULL
UNION ALL SELECT 'ods_user|完整性|city空值', COUNT(*) FROM ods_user WHERE city IS NULL OR trim(city)=''
UNION ALL SELECT 'ods_user|完整性|email空值', COUNT(*) FROM ods_user WHERE email IS NULL OR trim(email)='';
SELECT 'ods_user|完整性|register_date空值' AS item, COUNT(*) AS v FROM ods_user WHERE register_date IS NULL OR trim(register_date)=''
UNION ALL SELECT 'ods_user|完整性|member_level空值', COUNT(*) FROM ods_user WHERE member_level IS NULL OR trim(member_level)=''
UNION ALL SELECT 'ods_user|完整性|phone空值', COUNT(*) FROM ods_user WHERE phone IS NULL OR trim(phone)='';
SELECT 'ods_user|唯一性|user_id重复行数' AS item, COUNT(*)-COUNT(DISTINCT user_id) AS v FROM ods_user;
SELECT 'ods_user|有效性|age<0或>120' AS item, COUNT(*) AS v FROM ods_user WHERE age<0 OR age>120;
SELECT 'ods_user|有效性|gender异常取值' AS item, COUNT(*) AS v FROM ods_user WHERE gender NOT IN ('男','女');
SELECT 'ods_user|一致性|register_date非标准格式' AS item, COUNT(*) AS v FROM ods_user WHERE register_date NOT RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$';
SELECT 'ods_user|一致性|phone带横杠' AS item, COUNT(*) AS v FROM ods_user WHERE phone LIKE '%-%';
SELECT 'ods_user|一致性|gender分布' AS item, concat(gender,'=',COUNT(*)) AS v FROM ods_user GROUP BY gender;
SELECT 'ods_user|一致性|member_level分布' AS item, concat(member_level,'=',COUNT(*)) AS v FROM ods_user GROUP BY member_level;

-- ods_product
SELECT 'ods_product|完整性|launch_date空值' AS item, COUNT(*) AS v FROM ods_product WHERE launch_date IS NULL OR trim(launch_date)=''
UNION ALL SELECT 'ods_product|完整性|price空值', COUNT(*) FROM ods_product WHERE price IS NULL;
SELECT 'ods_product|唯一性|product_id重复行数' AS item, COUNT(*)-COUNT(DISTINCT product_id) AS v FROM ods_product;
SELECT 'ods_product|有效性|price<=0' AS item, COUNT(*) AS v FROM ods_product WHERE price<=0;
SELECT 'ods_product|有效性|price>10000异常高价' AS item, COUNT(*) AS v FROM ods_product WHERE price>10000;
SELECT 'ods_product|有效性|cost>price倒挂' AS item, COUNT(*) AS v FROM ods_product WHERE cost>price;
SELECT 'ods_product|有效性|stock<0' AS item, COUNT(*) AS v FROM ods_product WHERE stock<0;
SELECT 'ods_product|一致性|category分布' AS item, concat(category,'=',COUNT(*)) AS v FROM ods_product GROUP BY category;
SELECT 'ods_product|一致性|brand分布' AS item, concat(brand,'=',COUNT(*)) AS v FROM ods_product GROUP BY brand;

-- ods_store
SELECT 'ods_store|完整性|store_name空值' AS item, COUNT(*) AS v FROM ods_store WHERE store_name IS NULL OR trim(store_name)=''
UNION ALL SELECT 'ods_store|唯一性|store_id重复行数', COUNT(*)-COUNT(DISTINCT store_id) FROM ods_store
UNION ALL SELECT 'ods_store|有效性|area<=0', COUNT(*) FROM ods_store WHERE area<=0;

-- ods_order
SELECT 'ods_order|完整性|user_id空值' AS item, COUNT(*) AS v FROM ods_order WHERE user_id IS NULL OR trim(user_id)=''
UNION ALL SELECT 'ods_order|完整性|pay_amount空值', COUNT(*) FROM ods_order WHERE pay_amount IS NULL;
SELECT 'ods_order|唯一性|order_id重复行数' AS item, COUNT(*)-COUNT(DISTINCT order_id) AS v FROM ods_order;
SELECT 'ods_order|有效性|pay_amount<0' AS item, COUNT(*) AS v FROM ods_order WHERE pay_amount<0;
SELECT 'ods_order|有效性|discount越界' AS item, COUNT(*) AS v FROM ods_order WHERE discount_amount<0 OR discount_amount>pay_amount;
SELECT 'ods_order|一致性|order_date非标准格式' AS item, COUNT(*) AS v FROM ods_order WHERE order_date NOT RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2}$';
SELECT 'ods_order|一致性|pay_type分布' AS item, concat(pay_type,'=',COUNT(*)) AS v FROM ods_order GROUP BY pay_type;
SELECT 'ods_order|一致性|order_status分布' AS item, concat(order_status,'=',COUNT(*)) AS v FROM ods_order GROUP BY order_status;
SELECT 'ods_order|一致性|channel分布' AS item, concat(channel,'=',COUNT(*)) AS v FROM ods_order GROUP BY channel;

-- ods_order_item
SELECT 'ods_order_item|唯一性|item_id重复行数' AS item, COUNT(*)-COUNT(DISTINCT item_id) AS v FROM ods_order_item;
SELECT 'ods_order_item|有效性|quantity<=0' AS item, COUNT(*) AS v FROM ods_order_item WHERE quantity<=0;
SELECT 'ods_order_item|有效性|quantity>99' AS item, COUNT(*) AS v FROM ods_order_item WHERE quantity>99;
SELECT 'ods_order_item|有效性|unit_price<=0' AS item, COUNT(*) AS v FROM ods_order_item WHERE unit_price<=0;
SELECT 'ods_order_item|有效性|discount越界' AS item, COUNT(*) AS v FROM ods_order_item WHERE discount<0 OR discount>1;

-- ods_user_behavior
SELECT 'ods_user_behavior|完整性|behavior_type空值' AS item, COUNT(*) AS v FROM ods_user_behavior WHERE behavior_type IS NULL OR trim(behavior_type)=''
UNION ALL SELECT 'ods_user_behavior|唯一性|behavior_id重复行数', COUNT(*)-COUNT(DISTINCT behavior_id) FROM ods_user_behavior;
SELECT 'ods_user_behavior|一致性|behavior_type分布' AS item, concat(behavior_type,'=',COUNT(*)) AS v FROM ods_user_behavior GROUP BY behavior_type;
