# 第 2 周 AI 协同日志

- 团队：云购生活数仓项目组　成员：王宇航　填写日期：2026-11-01

---

## 一、使用的 AI 工具 / 模型

- 工具名称：Trae IDE（AI 编程助手）　模型版本：DeepSeek-V3 / Kimi
- 辅助工具：GitHub Copilot（SQL 片段补全）

---

## 二、AI 协同记录表（至少 5 条）

| 序号 | 提问 / 任务描述 | AI 产出摘要 | 人工修改与验证 | 是否采纳 |
|------|----------------|-------------|----------------|----------|
| 1 | 根据第2周任务书与部署手册，列出 7 个子任务的框架及对应知识点 | 输出"清洗进阶→维度建模→EDA"的完整框架，含每步涉及的 Hive 概念（分区/分桶/窗口函数/ORC） | 核对任务书原文，确认框架覆盖全部 7 子任务；指出手册中 `percentile()` 误用等 4 处错误 | 是 |
| 2 | 生成子任务 1~3 的三个清洗脚本（枚举标准化/异常值格式/拆分合并编码映射） | 生成 clean_enum_standard.sql、clean_abnormal_format.sql、clean_split_merge.sql | 在 beeline 实跑；发现 dwd_order 恢复成 15600 行（去重丢失），反馈后 AI 在 dwd_order 映射中补 `ROW_NUMBER() ... WHERE rn=1` | 是 |
| 3 | 清洗脚本执行报错：SemanticException Table not found 'dwd_user' | AI 定位为自引用 bug（DROP 原表后又 FROM 原表），给出 `_tmp` 中转表模式：先备份→DROP→重建→删 tmp | 按新模式重跑 5 张表全部成功；逐表核对行数与清洗后取值 | 是 |
| 4 | 动态分区加载失败：too many dynamic partitions (上限 100，实际 101) | AI 定位默认参数限制，在 load_dwd.sql 头部加 `SET hive.exec.max.dynamic.partitions=2000` 与 `.pernode=2000` | 重跑成功，`SHOW PARTITIONS dwd_order_fact` 验证 101 个分区按日期正确生成 | 是 |
| 5 | 质量对比查询报错 Counters limit exceeded | AI 将 7 个指标的大 UNION ALL 拆成 14 条独立 SELECT，并加 `SET tez.counters.max=5000` | 重跑通过；7 项修复率全部实测为 100%，行数变化合理（仅去重减少 600 行） | 是 |
| 6 | 分位数预计算报错：`percentile` 函数参数类型不匹配 | AI 指出 Hive 中 DOUBLE 列必须用 `percentile_approx(col, 0.99, 1000)`，`percentile` 只吃 BIGINT | 替换后实测 pay_amount P99 = 5,510,776.62，与 MIN(-4994.73) 共同支撑异常值阈值设定 | 是 |
| 7 | 设计 DWD 层星型模型：事实表分区 + 明细表分桶 | AI 给出 dwd_order_fact（按 order_date 动态分区）+ dwd_order_item_fact（按 product_id 分 8 桶）+ 4 张维度表 DDL | 核对分区字段未写入列定义、`STORED AS ORC` + ZLIB 压缩；用 `DESCRIBE FORMATTED` 验证分桶键 | 是 |
| 8 | 基于 DWD 层完成探索性分析（KPI/品类/渠道/会员/窗口函数） | AI 生成 eda_basic.sql 共 8 段分析，品类分析改走 dwd_order_item_fact JOIN dim_product（修正手册中错误的 join 路径） | 逐段实跑记录真实数值（GMV 16.39 亿、AOV 10.9 万、TOP 用户 U000202 消费 1710 万），写入简报 | 是 |

> 说明：本周共 8 条有效协同记录。AI 负责"生成 + 定位 + 修复建议"，人工负责"实跑验证 + 业务合理性判断 + 最终采纳决策"。

---

## 三、AI 产出成果清单

- 由 AI 生成的内容（代码 / SQL / 文案）：3 个清洗脚本、create_dim.sql、create_fact.sql、load_dwd.sql、eda_basic.sql、quality_compare.sql 的初版；三份报告（质量对比/架构设计/分析简报）的框架与初稿
- 由人工编写的内容：异常值处理策略选型说明（为何填充而非删除）、遗留问题的业务解释、简报中 6 条核心发现的业务解读
- 人机协作完成的内容：清洗脚本的 `_tmp` 中转模式修复、动态分区参数调优、EDA 中品类分析 join 路径修正、报告中的真实数据核对

---

## 四、问题与解决

- 遇到的问题：① 清洗脚本自引用导致表丢失；② 动态分区数超默认上限；③ Tez counter 超限导致质量对比查询失败；④ dwd_order 去重逻辑被后续脚本覆盖导致行数回退
- AI 是否有效解决：是。AI 对 Hive 报错信息定位准确（自引用、分区上限、counter 上限均一次命中根因），修复方案可直接落地
- 最终如何解决：全部按 AI 修复方案实跑验证通过；对"去重丢失"这类逻辑回退问题，人工通过行数比对发现异常后反馈 AI 补齐 `ROW_NUMBER` 去重，形成"生成→验证→反馈→修复"的闭环

---

## 五、反思与总结

- AI 协同带来的价值：将 7 个子任务从"看手册抄示例"变为"理解原理后生成可跑代码"，踩坑（报错）后的定位速度远快于人工翻文档；三份报告初稿节省了至少一半的写作时间
- AI 的局限与风险：① 初版脚本存在逻辑缺陷（自引用、去重遗漏），若不经实跑验证直接提交会产出错误数据；② 对手册中的错误（如 `percentile` 误用）只能在使用时发现，不能提前预知；③ 业务判断（如负金额取绝对值是否等于退款）仍需人工确认
- 本次协作中我的能力提升：掌握了 Hive 动态分区/分桶的参数调优、Tez 执行限制的排查思路、维度建模中事实表与维度表的判定原则；学会了"不盲信 AI 产出，必须实跑验证"的协作节奏
- 对 AI 协同的改进建议：① 生成脚本时主动加入行数校验 SELECT，便于人工快速验证；② 对含状态依赖的操作（DROP/CREATE）主动提示风险；③ 建议将"实跑验证"固化为每条记录的必填环节，形成习惯
